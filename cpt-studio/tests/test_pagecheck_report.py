"""Release 4.5's page warnings in the reports (studio.exports, studio.physician_report, studio.physician_pdf;
studio.customer.report_state): the PDF's Page checks section - drawn only when the round's check prints something, and
whatever release 3 prints - and the noted quotes' locators carrying the note's short words, from the page's own notes;
never a line note's sentence, nor anything of the per-line rule's note on an uncited line (the lead's D988), which the
page and the API show and the PDF does not: each uncited quote already reads "The coding review's quotation, not checked
against the document" (the lead's D991) - so a checked round's PDF prints its page notes once and says "not checked
against" once for each uncited quote; a report of a round with no check, or a check of every page that found nothing,
byte for byte as before, with an uncited line or without; the Excel file printing nothing of it; and the state a report
carries naming the check only when the report prints it, so a report release 4.4 made of a checked round after a
switch-back is made again and no other report goes stale - a PDF release 4.4 stored of a round it coded with every
quoted line cited is answered as stored, its bytes and its state unchanged, never made again nor counted toward a
limit; with an uncited quote, release 4.6's words for its label make it again, once (the clinical lens's R46-LENS-7:
the state's 'quotes'). Release 4.6 (R46-6) words them plainly: the section is "Pages to check", the page panel's own heading, each
uncited quote reads "Quoted by the coding review, not matched to the file word for word" and a noted quote's short
words say "not matched" (or "matched to hidden text", of a citation) - so a checked round's PDF says "not matched to
the file word for word" once for each uncited quote. Synthetic rounds only."""
import hashlib
import io
import itertools
import json
import zipfile
from datetime import timedelta
from unittest import mock

from django.test import TestCase

from studio import audit, customer, exports, jobs, models, pagecheck, physician_report, physician_xlsx, state
from tests.support import rounds as r
from tests.test_exports import counters
from tests.test_physician_report_r3 import (ROUND_ICD10, T0, USER, decided, encounter_double, flat, listed_reports,
                                            recorded_state, round_double)

Round = models.CodingRound
DRAFT, APPROVED = models.ExportArtifact.DRAFT, models.ExportArtifact.APPROVED
SHA = 'f' * 64


def page(n, **facts):
    base = {'n': n, 'read': True, 'chars': 1500, 'hidden': 0, 'cover': 0.0, 'dpi': None, 'paints': 0,
            'turn': [1500, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
    return {**base, **facts}


def stored(*pages_, total=None):
    return pagecheck.record({'ok': True, 'pages': total if total is not None else len(pages_), 'fields': 0,
                             'xfa': False, 'late': False, 'page': list(pages_)}, SHA)


SCAN = {'chars': 0, 'cover': 1.0, 'dpi': 300.0, 'turn': [0, 0, 0, 0]}
OCR = {'chars': 1400, 'hidden': 1400, 'cover': 1.0, 'dpi': 300.0}
FACTS = stored(page(1), page(2, **SCAN), page(3, **OCR))
NOTHING_FOUND = stored(page(1), page(2))
CITED = 'Hidden words the API cited.'
# the per-line rule's sentence (the lead's D988) on an uncited code line: the page's and the API's - a report prints
# nothing of it (the lead's D991: REVIEW_QUOTE labels each of the line's quotes already)
UNCITED = ('The quotes for this code were not matched to the file word for word. Compare them with the document before '
           'approving.')
# release 4.6 (R46-6; R46-LENS-1's words): the per-line rule's own clause beside a page's words, which a report never
# prints either
MERGED_CLAUSE = 'and were not matched to the file word for word'
EVERY_LINE_CITED = {'L1': [{'text': 'Scanned words the API cited.', 'page': 2, 'source': 'reader'}],
                    'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}],
                    'L3': [{'text': 'Typed words the API cited.', 'page': 1, 'source': 'reader'}]}
# the two citation sets every no-stale proof runs with: codes()' L2 cited alone (None: doubled's and written's default),
# so L1 and L3 are uncited and take the per-line note on the page and in the API; or every line cited
CITATIONS = {'L1 and L3 uncited': None, 'every line cited': EVERY_LINE_CITED}


def codes():
    return [r.row('45385', 'ready', line='L1', evidence=[{'quote': 'A made-up passage on the scan.', 'page': 2}]),
            r.row('45380', 'ready', line='L2'),
            r.row('45378', 'ready', line='L3', evidence=[{'quote': 'Typed words.', 'page': 1}])]


ENCOUNTER = encounter_double()  # one document for every render: its reference is drawn in the report


def doubled(facts, kind=DRAFT, rows=None, citations=None):
    """(the snapshot, the PDF bytes) of a round double with ``facts`` as its page check (``rows`` and ``citations``:
    codes() and L2's citation on page 3, unless given)."""
    rows = rows if rows is not None else codes()
    round_ = round_double(rows, citations=citations if citations is not None else {
        'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
    round_.page_facts = facts
    current = {row['line']: decided() for row in rows}
    encounter = ENCOUNTER
    with mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
        snap = exports.snapshot(encounter, round_, current, kind, USER, T0 + timedelta(hours=1))
        return snap, physician_report.render(snap, encounter=encounter, round_=round_)


def said_of_each_quote(text) -> str:
    """``text`` (a report's) without the review-scope row a report whose every quote is the coding review's own prints
    once (physician_report._excerpt_scope's SCOPE_QUOTED, release 4.6's words since R46-LENS-8: "The coding review's
    own quotations, not matched to the file word for word") - a statement of the report, never of a quote - so what is
    left says "not matched to the file word for word" only on the quotes' locators (REVIEW_QUOTE, release 4.6's
    words)."""
    return text.replace(physician_report.SCOPE_QUOTED, '')


def uncited_quotes(snap, citations) -> int:
    """How many quotes the report of ``snap`` prints as the coding review's own (its code lines' quotes with no
    citation, each labelled REVIEW_QUOTE); ``citations`` as given to doubled."""
    round_ = round_double([], citations=citations if citations is not None else {
        'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
    index = customer.citation_index(round_)
    return sum(len(item['quotes']) for item in snap['items'] if not customer.cited(item, index))


class PdfTests(TestCase):
    def test_no_check_or_nothing_found_prints_nothing_byte_for_byte(self):
        # the lead's D991: repair 3 of the per-line rule (D988) printed an uncited line's note under its quotes with no
        # check too, so this held only for rounds with every line cited; the PDF prints nothing of that note again (each
        # uncited quote already reads REVIEW_QUOTE), so it holds with uncited lines as it did before the rule
        for (name, citations), kind in itertools.product(CITATIONS.items(), (DRAFT, APPROVED)):
            with self.subTest(citations=name, kind=kind):
                none_snap, none_pdf = doubled(None, kind, citations=citations)
                empty_snap, empty_pdf = doubled(NOTHING_FOUND, kind, citations=citations)
                self.assertIsNone(none_snap['release_3']['pages'])
                self.assertIsNone(empty_snap['release_3']['pages'])
                self.assertEqual(empty_pdf, none_pdf)
                self.assertNotIn('Pages to check', flat(none_pdf))
                self.assertNotIn(UNCITED, flat(none_pdf))

    def test_an_uncited_lines_note_is_the_pages_and_the_apis_and_the_pdf_prints_nothing_of_it(self):
        # the lead's D991: with no check (a round release 4.4 coded) or one that found nothing, L1 and L3 (the coding
        # review's own quotes) take the per-line note on the page and in the API (D988) - and the PDF of the round is
        # the PDF made with no line note at all, byte for byte, each uncited quote saying "not checked against" once
        # (REVIEW_QUOTE) - where repair 3 printed the note under the quotes, saying it again
        round_ = round_double(codes(), citations={'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
        index = customer.citation_index(round_)
        for facts in (None, NOTHING_FOUND):
            shown = {row['line']: customer.code_json(row, index, None, False, page_facts=facts)['page_note']
                     for row in customer.line_rows(round_)}
            self.assertEqual({line: note and (note['kinds'], note['pages'], note['text'])
                              for line, note in shown.items()},
                             {'L1': ([], [], UNCITED), 'L2': None, 'L3': ([], [], UNCITED)})
            for kind in (DRAFT, APPROVED):
                with self.subTest(facts=bool(facts), kind=kind):
                    snap, pdf = doubled(facts, kind)
                    with mock.patch.object(customer, 'page_note', return_value=None):  # no line note at all
                        _bare_snap, bare = doubled(facts, kind)
                    self.assertEqual(pdf, bare)
                    text = flat(pdf)
                    self.assertNotIn(UNCITED, text)
                    self.assertNotIn(MERGED_CLAUSE, text)
                    self.assertEqual(text.count(f'{physician_report.REVIEW_QUOTE} · Page 2'), 1)  # L1's quote
                    self.assertEqual(text.count(f'{physician_report.REVIEW_QUOTE} · Page 1'), 1)  # L3's quote
                    self.assertEqual(uncited_quotes(snap, None), 2)
                    self.assertEqual(text.count(f'{physician_report.REVIEW_QUOTE} · '), 2)
                    self.assertEqual(said_of_each_quote(text).count('not matched to the file word for word'), 2)  # once for each quote

    def test_a_picture_page_with_some_text_is_printed_with_the_possibility_never_the_sure_words(self):
        # the re-attack's R46C-4: the PDF prints the panel's sentence, so a scan with a small hidden layer reads as
        # the panel says it - its words may be searchable - and its report's mark follows the words
        facts = stored(page(1), page(2, **{**SCAN, 'chars': 30, 'hidden': 30}), page(3, **OCR))
        text = flat(doubled(facts)[1])
        self.assertIn('Page 2 is a scan or photo of a page. Some of its words may be searchable, but quotes from it '
                      'may not be matched to the file word for word', text)
        self.assertNotIn('so its words cannot be searched', text)
        self.assertIn('Page 2 is a scan or photo of a page, so its words cannot be searched.', flat(doubled(FACTS)[1]))
        self.assertNotEqual(pagecheck.report_mark(facts), pagecheck.report_mark(FACTS))

    def test_the_page_checks_section_and_the_noted_quotes(self):
        snap, pdf = doubled(FACTS)
        text = flat(pdf)
        self.assertIn('PAGES TO CHECK', text.upper())  # release 4.6: the page panel's own heading
        self.assertIn('Page 2 is a scan or photo of a page, so its words cannot be searched. Quotes from it cannot be '
                      'matched to the file word for word', text)
        self.assertIn('Page 3 is a scan or photo of a page with hidden text behind it, usually added by the scanner.',
                      text)
        self.assertIn(f'{physician_report.REVIEW_QUOTE} · Page 2 · not matched: scan or photo of a page', text)
        self.assertIn('Page 3 · matched to hidden text', text)
        self.assertNotIn('Page 1 · not matched', text)  # a typed page's quote is not noted
        self.assertIn(physician_report.REVIEW_QUOTE, text)  # the existing words survive beside the note's
        notes = snap['release_3']['pages']['notes']
        # the lead's D991: L3, typed and uncited, takes the per-line rule's note alone (D988) on the page and in the
        # API; a report prints nothing of it, so the report's notes are the page rules' alone, as before the rule
        # (repair 3 listed L3 too)
        self.assertEqual(sorted(notes), ['L1', 'L2'])
        # no line note's sentence is printed (D983): not L1's merged one - its clause would say "not checked" again
        # beside REVIEW_QUOTE (D991) - nor L2's, nor the per-line rule's alone (repair 3 printed the first and the last)
        for sentence in (notes['L1']['text'], notes['L2']['text'], UNCITED):
            self.assertNotIn(sentence, text)
        self.assertNotIn(MERGED_CLAUSE, text)

    def test_a_checked_rounds_pdf_prints_its_page_notes_once_and_not_checked_once_for_each_quote(self):
        # the lead's D991: a check that warns prints as it did before the per-line rule - its sentences once, in the
        # Page checks section, and each noted quote's own page's short words once, after its locator - and no line's
        # note sentence beside them, so each uncited quote says "not checked against" once (REVIEW_QUOTE); repair 3
        # printed the merged note under the quotes too, naming the page again and saying "not checked against the file".
        # The short words name the noted page's kind ("not checked: picture of a page"), once for each noted uncited
        # quote, as before the rule (refutation D976)
        four = stored(page(1), page(2, **SCAN), page(3, **OCR), page(4, widgets=3))
        rows = [r.row('45385', 'ready', line='L1', evidence=[{'quote': 'Words on the hidden layer.', 'page': 3}]),
                r.row('45380', 'ready', line='L2', evidence=[{'quote': 'Scanned words.', 'page': 2},
                                                              {'quote': 'Typed into a field.', 'page': 4}]),
                r.row('45378', 'ready', line='L3', evidence=[{'quote': 'Typed words.', 'page': 1}])]
        cases = {'codes(), L2 cited on the hidden text': (FACTS, None, None, 2, 1),
                 'four pages, no line cited': (four, rows, {}, 4, 3)}
        for (name, (facts, rows_, citations, uncited, noted)), kind in itertools.product(cases.items(),
                                                                                        (DRAFT, APPROVED)):
            with self.subTest(case=name, kind=kind):
                snap, pdf = doubled(facts, kind, rows=rows_, citations=citations)
                text = flat(pdf)
                check = pagecheck.page_check(facts)
                self.assertEqual(text.upper().count('PAGES TO CHECK'), 1)
                for sentence in [check['text'], *(item['text'] for item in check['warnings'])]:
                    if sentence:
                        self.assertEqual(text.count(sentence), 1, sentence)
                notes = snap['release_3']['pages']['notes']
                self.assertTrue(notes)
                for note in notes.values():  # printed as short words alone, never as a sentence
                    self.assertNotIn(note['text'], text)
                self.assertNotIn(UNCITED, text)
                self.assertEqual(uncited_quotes(snap, citations), uncited)
                self.assertEqual(text.count(f'{physician_report.REVIEW_QUOTE} · '), uncited)  # on each one's locator
                self.assertEqual(said_of_each_quote(text).count('not matched to the file word for word'), uncited)  # and nowhere else
                self.assertNotIn(MERGED_CLAUSE, text)  # the per-line rule's clause, never
                self.assertEqual(text.count('not matched:'), noted)  # each noted uncited quote's page's short words

    def test_each_noted_quote_takes_its_own_pages_words_and_an_uncited_one_is_never_checked(self):
        # refutation D976 (MEDIUM): one set of words, the note's first kind, went on every noted quote - an uncited
        # quote on a page with hidden text read "checked against hidden text", and a typed form page's "picture of a
        # page" - where the page's own note said otherwise
        facts = stored(page(1), page(2, **SCAN), page(3, **OCR), page(4, widgets=3))
        rows = [r.row('45385', 'ready', line='L1', evidence=[{'quote': 'Words on the hidden layer.', 'page': 3}]),
                r.row('45380', 'ready', line='L2', evidence=[{'quote': 'Scanned words.', 'page': 2},
                                                              {'quote': 'Typed into a field.', 'page': 4}]),
                r.row('45378', 'ready', line='L3', evidence=[{'quote': 'On the hidden layer.', 'page': 3},
                                                              {'quote': 'In a field.', 'page': 4}])]
        snap, pdf = doubled(facts, rows=rows, citations={})
        text = flat(pdf)
        notes = snap['release_3']['pages']['notes']
        # the page's note, merged with the per-line rule's clause (D988) - the PDF prints its short words alone (D991)
        self.assertTrue(notes['L1']['text'].startswith('The quotes for this code come from page 3, a scan or photo of a '
                                                       'page with hidden text behind it, and were not matched to the '
                                                       'file word for word'))
        self.assertNotIn(notes['L1']['text'], text)
        self.assertIn(f'{physician_report.REVIEW_QUOTE} · Page 3 · not matched: page with hidden text', text)
        self.assertNotIn('matched to hidden text', text)  # the API matched no uncited quote to anything
        self.assertIn('Page 2 · not matched: scan or photo of a page', text)
        self.assertIn('Page 4 · not matched: fill-in boxes', text)  # its own page's words, not the line's first kind
        self.assertNotIn('Page 4 · not matched: scan or photo of a page', text)
        self.assertNotIn('Page 4 · not matched: page with hidden text', text)
        self.assertEqual(snap['release_3']['pages']['words'], {
            'L1': {3: 'not matched: page with hidden text'},
            'L2': {2: 'not matched: scan or photo of a page', 4: 'not matched: fill-in boxes'},
            'L3': {3: 'not matched: page with hidden text', 4: 'not matched: fill-in boxes'}})

    def test_the_report_names_the_pages_notes_as_the_page_does(self):
        # the page's own notes, every one a report prints something of (pagecheck.reported) - the lead's D991: L3's, the
        # per-line rule's note alone on its typed page (D988), is the page's and the API's, never a report's
        snap, _pdf = doubled(FACTS)
        round_ = round_double(codes(), citations={'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
        index = customer.citation_index(round_)
        page_notes = {row['line']: customer.code_json(row, index, None, False, page_facts=FACTS)['page_note']
                      for row in customer.line_rows(round_)}
        self.assertEqual(page_notes['L3'], {'kinds': [], 'pages': [], 'text': UNCITED, 'reads': None})
        self.assertEqual({line for line, note in page_notes.items() if pagecheck.reported(note)}, {'L1', 'L2'})
        self.assertEqual(snap['release_3']['pages']['notes'],
                         {line: note for line, note in page_notes.items() if pagecheck.reported(note)})

    def test_a_check_that_did_not_run_says_why_in_the_report(self):
        snap, pdf = doubled(pagecheck.record({'ok': False, 'error': 'time'}, SHA))
        self.assertIn('CPT Studio could not look at these pages for scans or hidden text (the file took too long to '
                      'read).', flat(pdf))
        # the uncited L1 and L3 take the per-line rule's note alone (D988): no report prints it (D991)
        self.assertEqual(snap['release_3']['pages']['notes'], {})
        self.assertNotIn(UNCITED, flat(pdf))

    def test_the_section_is_drawn_whatever_release_3_prints(self):
        snap, _pdf = doubled(FACTS)
        self.assertIs(snap['release_3']['shown'], False)  # no release-3 content: the report is release 2's (U-Q4)
        report = physician_report.build(snap, encounter=encounter_double(), round_=round_double(codes()), all_lines=3)
        self.assertEqual(report.page_checks_title, physician_report.PAGE_CHECKS_TITLE)
        self.assertEqual(report.page_checks, tuple(item['text'] for item in pagecheck.page_check(FACTS)['warnings']))
        plain = physician_report.build(doubled(None)[0], encounter=encounter_double(), round_=round_double(codes()),
                                       all_lines=3)
        # never in a row's details or its evidence reference, which the Excel file's check compares
        self.assertEqual([(row.details, row.evidence_ref) for row in report.rows],
                         [(row.details, row.evidence_ref) for row in plain.rows])
        self.assertEqual(plain.page_checks_title, '')


class ReportStateTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def written(self, facts, citations=None):
        enc = self.encounter()
        round_ = r.write_round(enc, codes=codes(), citations=citations if citations is not None else {
            'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
        Round.objects.filter(pk=round_.pk).update(page_facts=facts)
        return enc

    def post(self, enc, kind=DRAFT, fmt='pdf'):
        answer = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': fmt, 'round': state.latest_round(enc).number}), content_type='application/json')
        return answer.status_code, answer.json()

    def api_notes(self, enc) -> dict:
        """{line: page_note} of the document's code lines and diagnoses, as the API serves them to the page."""
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        payload = answer.json()
        return {item['line']: item['page_note'] for item in [*payload['codes'], *payload['diagnoses']]}

    def stored_by_release_44(self, enc, content=b'%PDF-1.4 synthetic\n%%EOF'):
        """A draft of the latest round stored as release 4.4 stored it: its state with no 'pages'."""
        round_ = state.latest_round(enc)
        export = models.ExportArtifact.objects.create(
            encounter=enc, round=round_, kind=DRAFT, fmt=exports.PDF, filename='CPT-Studio-draft-r44.pdf',
            content=content, sha256=hashlib.sha256(content).hexdigest(), created_by=self.reviewer)
        made = customer.report_state(enc.pk)  # no round: what release 4.4's report_state recorded
        self.assertNotIn('pages', made)
        audit.record(self.ws, customer.EXPORT_MADE, encounter=enc, actor=self.reviewer, export=str(export.pk),
                     round=str(round_.pk), number=round_.number, kind=DRAFT, fmt=exports.PDF,
                     **{customer.MADE_FROM: {**made, 'offers': None}})
        return export

    def test_the_state_names_the_check_only_when_the_report_prints_it(self):
        # the lead's D991: with an uncited line (codes()' L1 and L3) and with every line cited alike - repair 3 named
        # the uncited lines' per-line notes (D988) in the state with no check and with a clean one too
        encrypted = pagecheck.record({'ok': False, 'error': 'encrypted'}, SHA)
        for (name, citations), (facts, named) in itertools.product(
                CITATIONS.items(), ((FACTS, True), (NOTHING_FOUND, False), (None, False), (encrypted, True))):
            with self.subTest(facts=facts and facts.get('error') or bool(facts), citations=name):
                enc = self.written(facts, citations)
                status, made = self.post(enc)
                self.assertEqual(status, 201)
                recorded = recorded_state(made['id'])
                self.assertEqual('pages' in recorded, named)
                if named:
                    self.assertEqual(recorded['pages'], customer.page_mark(state.latest_round(enc)))

    def test_a_report_release_44_made_of_a_checked_round_is_made_again(self):
        enc = self.written(FACTS)
        earlier = self.stored_by_release_44(enc)
        self.assertEqual(listed_reports(self.client, enc), [('draft', False)])
        status, made = self.post(enc)
        self.assertEqual(status, 201)
        self.assertNotEqual(made['id'], str(earlier.pk))
        self.assertEqual(listed_reports(self.client, enc), [('draft', True), ('draft', False)])
        again, answer = self.post(enc)
        self.assertEqual((again, answer['id']), (200, made['id']))  # answered again: current

    def test_the_mark_follows_every_noted_lines_words(self):
        # refutation D976: what a report prints of the lines' notes is marked with the check's words, so the same check
        # with other notes - or words a later release rewrites - is another mark, and the report is made again
        enc = self.written(FACTS)
        round_ = state.latest_round(enc)
        mark = customer.page_mark(round_)
        self.assertEqual(mark, pagecheck.report_mark(FACTS, customer.page_lines(round_, FACTS)))
        # L3's per-line note (the lead's D988) prints nothing, so it is never marked (D991; repair 3 marked it)
        self.assertEqual(sorted(customer.page_lines(round_, FACTS)), ['L1', 'L2'])
        self.assertNotEqual(mark, pagecheck.report_mark(FACTS))
        with mock.patch.dict(pagecheck.QUOTE_SHORT, {'picture': 'other words'}):
            self.assertNotEqual(customer.page_mark(round_), mark)

    def test_the_mark_never_follows_a_line_notes_sentence_which_the_pdf_never_prints(self):
        # the second refutation (D983, LOW): the mark digested each noted line's sentence, which only the page shows, so
        # a later release rewording a page-only note sentence listed every stored PDF of a warned round as earlier and
        # charged its next request for a copy that prints the same. The lead's D991: the per-line rule's sentence
        # (D988: L3's alone, L1's merged with its page's words) is the page's too - repair 3 printed and marked it, so
        # rewording it would have made such reports again
        enc = self.written(FACTS)
        round_ = state.latest_round(enc)
        mark = customer.page_mark(round_)
        index = customer.citation_index(round_)

        def notes():
            return {row['line']: customer.page_note(row, index, FACTS)['text'] for row in customer.line_rows(round_)
                    if customer.page_note(row, index, FACTS)}

        before = notes()
        self.assertEqual(sorted(before), ['L1', 'L2', 'L3'])  # L1 on the scan, L3 typed, both uncited; L2 cited
        reworded = {name: getattr(pagecheck, name).replace('before approving.', 'before you approve.')
                    for name in ('NOTE_UNCHECKED', 'NOTE_HIDDEN', 'NOTE_HIDDEN_MAYBE', 'NOTE_UNCITED')}
        with mock.patch.multiple(pagecheck, **reworded):
            after = notes()
            self.assertTrue(all(after[line] != before[line] for line in before))  # the page's words did change...
            self.assertEqual(customer.page_mark(round_), mark)  # ...and the report's mark did not
        lines = customer.page_lines(round_, FACTS)
        self.assertEqual(set(lines['L1']), {'possible', 'words'})
        self.assertNotIn('L3', lines)

    def test_no_other_report_goes_stale(self):
        # every quoted line cited (the lead's D991). Release 4.6 (the clinical lens's R46-LENS-7): an uncited quote's
        # label and review-scope row are printed in other words than an earlier release's, so a stored PDF with one is
        # made again - test_a_pdf_stored_before_release_4_6_with_an_uncited_quote_is_made_again_once
        for facts in (None, NOTHING_FOUND):
            with self.subTest(facts=bool(facts)):
                enc = self.written(facts, EVERY_LINE_CITED)
                earlier = self.stored_by_release_44(enc)
                self.assertEqual(listed_reports(self.client, enc), [('draft', True)])
                again, answer = self.post(enc)
                self.assertEqual((again, answer['id']), (200, str(earlier.pk)))

    def test_a_pdf_release_44_stored_is_answered_as_stored_its_bytes_and_state_unchanged_and_never_counted(self):
        # the lead's D991: repair 3 printed an uncited line's per-line note (D988) in the PDF and named it in the
        # report's state, so at the install every PDF release 4.4 stored of a round it coded with an uncited line would
        # have been listed earlier and made again on its next request - counted toward the member's and the practice's
        # limits - for a sentence REVIEW_QUOTE already says on each such quote. With an uncited line or without, with no
        # check (a round release 4.4 coded) or a clean one: the stored PDF is current and answered as stored - the same
        # export and the same bytes - the state a report made now records is the state release 4.4 recorded, and no
        # report is made, recorded or counted; the page and the API keep the uncited lines' notes. Release 4.6 (the
        # clinical lens's R46-LENS-7): so for a round whose every quoted line is cited - with an uncited quote, the PDF
        # printed its label in an earlier release's words, and is made again once (the test below)
        copy = b'%PDF-1.4 a copy release 4.4 stored\n%%EOF'
        for (name, citations), facts in itertools.product({'every line cited': EVERY_LINE_CITED}.items(),
                                                          (None, NOTHING_FOUND)):
            with self.subTest(citations=name, facts=bool(facts)):
                enc = self.written(facts, citations)
                round_ = state.latest_round(enc)
                index = customer.citation_index(round_)
                uncited = {row['line'] for row in customer.line_rows(round_) if not customer.cited(row, index)}
                self.assertEqual(uncited, {'L1', 'L3'} if citations is None else set())
                self.assertEqual({line: note for line, note in self.api_notes(enc).items() if note},
                                 {line: {'kinds': [], 'pages': [], 'text': UNCITED, 'reads': None} for line in uncited})
                earlier = self.stored_by_release_44(enc, content=copy)
                recorded = recorded_state(str(earlier.pk))
                self.assertEqual(customer.report_state(enc.pk, round_, exports.PDF),
                                 {key: value for key, value in recorded.items() if key != 'offers'})
                self.assertIsNone(customer.page_mark(round_))
                made = models.ExportArtifact.objects.count()
                created = models.AuditEvent.objects.filter(event=customer.EXPORT_MADE).count()
                reused = models.AuditEvent.objects.filter(event='export.reused').count()
                counted = counters()
                self.assertEqual(listed_reports(self.client, enc), [('draft', True)])
                status, answer = self.post(enc)
                self.assertEqual((status, answer['id']), (200, str(earlier.pk)))
                self.assertEqual(self.client.get(answer['download_url']).content, copy)
                self.assertEqual(models.ExportArtifact.objects.count(), made)
                self.assertEqual(models.AuditEvent.objects.filter(event=customer.EXPORT_MADE).count(), created)
                self.assertEqual(models.AuditEvent.objects.filter(event='export.reused').count(), reused + 1)
                self.assertEqual(counters(), counted)  # counted toward no limit
                self.assertEqual(recorded_state(str(earlier.pk)), recorded)
                self.assertEqual(listed_reports(self.client, enc), [('draft', True)])

    def test_a_pdf_stored_before_release_4_6_with_an_uncited_quote_is_made_again_once(self):
        # the clinical lens's R46-LENS-7: a PDF stored before release 4.6 printed each quote the API cited none of
        # with the earlier label ("The coding review's quotation, not checked against the document") and, where every
        # quote was one, release 2's review-scope row; the report's state now carries the words a report prints of such
        # quotes (customer.quote_mark: physician_report.quote_words()), so that PDF - with no page check, or one that
        # found nothing, so no page mark - is listed earlier and made again on its next request, once, in release 4.6's
        # words. The page and the API keep the uncited lines' notes (D988)
        copy = b'%PDF-1.4 a copy an earlier release stored\n%%EOF'
        for facts in (None, NOTHING_FOUND):
            with self.subTest(facts=bool(facts)):
                enc = self.written(facts)  # L1 and L3 uncited
                round_ = state.latest_round(enc)
                mark = customer.quote_mark(round_)
                self.assertRegex(mark, r'^quotes-[0-9a-f]{32}$')
                self.assertIsNone(customer.page_mark(round_))
                self.assertEqual({line: note['text'] for line, note in self.api_notes(enc).items() if note},
                                 {'L1': UNCITED, 'L3': UNCITED})
                earlier = self.stored_by_release_44(enc, content=copy)
                self.assertNotIn('quotes', recorded_state(str(earlier.pk)))
                self.assertEqual(listed_reports(self.client, enc), [('draft', False)])
                made_count = models.ExportArtifact.objects.count()
                counted = counters()
                status, made = self.post(enc)
                self.assertEqual(status, 201)
                self.assertNotEqual(made['id'], str(earlier.pk))
                self.assertEqual(models.ExportArtifact.objects.count(), made_count + 1)
                self.assertNotEqual(counters(), counted)  # counted once, as every report made is
                self.assertEqual(recorded_state(made['id'])['quotes'], mark)
                text = flat(models.ExportArtifact.objects.get(pk=made['id']).content)
                self.assertIn(f'{physician_report.REVIEW_QUOTE} · ', text)
                self.assertEqual(listed_reports(self.client, enc), [('draft', True), ('draft', False)])
                again, answer = self.post(enc)
                self.assertEqual((again, answer['id']), (200, made['id']))  # answered again: current
        # the mark follows the words a report prints of such quotes, and is never made where none is printed
        round_ = state.latest_round(self.written(None))
        self.assertEqual(physician_report.quote_words(), (physician_report.REVIEW_QUOTE, physician_report.SCOPE_QUOTED,
                                                         physician_report.SCOPE_MIXED))
        for name in ('REVIEW_QUOTE', 'SCOPE_QUOTED', 'SCOPE_MIXED'):
            with self.subTest(words=name), mock.patch.object(physician_report, name, 'Other words, another release'):
                self.assertNotEqual(customer.quote_mark(round_), mark)
        self.assertIsNone(customer.quote_mark(state.latest_round(self.written(None, EVERY_LINE_CITED))))
        self.assertIsNone(customer.quote_mark(None))
        self.assertNotIn('quotes', customer.report_state(round_.encounter_id, round_, exports.XLSX))
        self.assertEqual(customer.report_state(round_.encounter_id, round_, exports.PDF)['quotes'], mark)

    def test_an_uncited_diagnosis_prints_nothing_of_its_note_on_the_real_path(self):
        # the lead's D991 on the real path (stored rows, the report made through the API): with no check, a diagnosis
        # whose quotes are its coding review's own (D1) takes the per-line note on the page and in the API (D988), and
        # the report prints its quote labelled REVIEW_QUOTE alone and records no 'pages' - repair 3 printed the note
        # under it and marked it; a code line with one quote of two located (L1, mixed) and a cited diagnosis (D2) take
        # no note
        enc = self.encounter()
        quoted = [{'quote': 'Typed words, first.', 'page': 1}, {'quote': 'Typed words, second.', 'page': 2}]
        rows = [r.row('45385', 'ready', line='L1', evidence=quoted)]
        diagnoses = [r.diagnosis_row('D1', 'K63.5', 'ready',
                                     evidence=[{'quote': 'A typed diagnosis quote.', 'page': 1}]),
                     r.diagnosis_row('D2', 'K57.30', 'ready', evidence=[{'quote': 'Another typed quote.', 'page': 1}])]
        cited_ = {line: [{'text': f'Located words of {line}.', 'page': 1, 'source': 'reader'}] for line in ('L1', 'D2')}
        round_ = r.write_round(enc, codes=rows, citations=cited_, diagnoses=diagnoses,
                               diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}})
        Round.objects.filter(pk=round_.pk).update(context={**round_.context, 'icd10': 'on'})
        noted = ('The quotes for this diagnosis were not matched to the file word for word. Compare them with the '
                 'document before approving.')
        self.assertEqual(self.api_notes(enc), {'L1': None,
                                               'D1': {'kinds': [], 'pages': [], 'text': noted, 'reads': None},
                                               'D2': None})
        status, made = self.post(enc)
        self.assertEqual(status, 201)
        text = flat(models.ExportArtifact.objects.get(pk=made['id']).content)
        self.assertIn('A typed diagnosis quote.', text)  # the diagnoses are printed (release 3's content)
        self.assertIn(f'{physician_report.REVIEW_QUOTE} · Page 1', text)  # D1's quote, the coding review's own
        self.assertNotIn(noted, text)
        self.assertNotIn(MERGED_CLAUSE, text)
        self.assertNotIn('pages', recorded_state(made['id']))
        self.assertIsNone(customer.page_mark(state.latest_round(enc)))
        # R46-LENS-7: D1's quote is printed with REVIEW_QUOTE, so the state carries those words
        self.assertEqual(recorded_state(made['id'])['quotes'], customer.quote_mark(state.latest_round(enc)))

    def approved(self, facts):
        enc = self.written(facts)
        for line, code in (('L1', '45385'), ('L2', '45380'), ('L3', '45378')):
            self.assertEqual(self.decide(enc, line, code, 'approve').status_code, 201)
        return enc

    def test_an_excel_file_never_names_the_check_nor_goes_stale_for_it(self):
        # refutation D976 (LOW): report_state added 'pages' whatever the format and changed_since compared it for every
        # export, so an approved Excel file release 4.4 made of a warned round (its state naming no check) was listed
        # earlier after the install, and the next request made - and charged - another file with the same cells
        enc = self.approved(FACTS)
        round_ = state.latest_round(enc)
        export = models.ExportArtifact.objects.create(
            encounter=enc, round=round_, kind=APPROVED, fmt=exports.XLSX, filename='CPT-Studio-approved-r44.xlsx',
            content=b'PK synthetic', sha256=hashlib.sha256(b'PK synthetic').hexdigest(), created_by=self.reviewer)
        made = customer.report_state(enc.pk)  # no round: what release 4.4's report_state recorded
        audit.record(self.ws, customer.EXPORT_MADE, encounter=enc, actor=self.reviewer, export=str(export.pk),
                     round=str(round_.pk), number=round_.number, kind=APPROVED, fmt=exports.XLSX,
                     writer=physician_xlsx.WRITER, **{customer.MADE_FROM: {**made, 'offers': None}})
        self.assertEqual(listed_reports(self.client, enc), [('approved', True)])
        status, answer = self.post(enc, kind=APPROVED, fmt='xlsx')
        self.assertEqual((status, answer['id']), (200, str(export.pk)))  # answered as stored: never charged again
        # a PDF of the same round names the check, and an Excel file made now does not
        status, made_pdf = self.post(enc, kind=APPROVED, fmt='pdf')
        self.assertEqual((status, recorded_state(made_pdf['id'])['pages']), (201, customer.page_mark(round_)))
        other = self.approved(FACTS)
        status, made_xlsx = self.post(other, kind=APPROVED, fmt='xlsx')
        self.assertEqual(status, 201)
        self.assertNotIn('pages', recorded_state(made_xlsx['id']))
        self.assertNotIn('quotes', recorded_state(made_xlsx['id']))  # R46-LENS-7: quotations are the PDF's alone
        self.assertNotIn('pages', customer.report_state(other.pk, state.latest_round(other), exports.XLSX))
        self.assertIn('pages', customer.report_state(other.pk, state.latest_round(other), exports.PDF))

    def test_the_excel_file_prints_nothing_of_it(self):
        enc = self.written(FACTS)
        for line, code in (('L1', '45385'), ('L2', '45380'), ('L3', '45378')):
            self.assertEqual(self.decide(enc, line, code, 'approve').status_code, 201)
        status, made = self.post(enc, kind=APPROVED, fmt='xlsx')
        self.assertEqual(status, 201)
        data = self.client.get(made['download_url']).content
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            words = ' '.join(package.read(name).decode('utf-8', 'replace') for name in package.namelist())
        self.assertNotIn('scan or photo of a page', words)
        self.assertNotIn('not matched:', words)
        self.assertNotIn('matched to the file word for word', words)  # nor the per-line rule's note on L1 and L3 (D988)
