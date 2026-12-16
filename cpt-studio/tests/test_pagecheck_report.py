"""Release 4.5's page warnings in the reports (studio.exports, studio.physician_report, studio.physician_pdf;
studio.customer.report_state): the PDF's Page checks section - drawn only when the round's check prints something, and
whatever release 3 prints - and the noted quotes' locators carrying the note's short words, from the page's own notes; a
report of a round with no check, or a check of every page that found nothing, byte for byte as before; the Excel file
printing nothing of it; and the state a report carries naming the check only when the report prints it, so a report
release 4.4 made of a checked round after a switch-back is made again and no other report goes stale. Synthetic rounds
only."""
import io
import json
import zipfile
from datetime import timedelta
from unittest import mock

from django.test import TestCase

from studio import audit, customer, exports, jobs, models, pagecheck, physician_report, physician_xlsx, state
from tests.support import rounds as r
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


class PdfTests(TestCase):
    def test_no_check_or_nothing_found_prints_nothing_byte_for_byte(self):
        for kind in (DRAFT, APPROVED):
            with self.subTest(kind=kind):
                none_snap, none_pdf = doubled(None, kind)
                empty_snap, empty_pdf = doubled(NOTHING_FOUND, kind)
                self.assertIsNone(none_snap['release_3']['pages'])
                self.assertIsNone(empty_snap['release_3']['pages'])
                self.assertEqual(empty_pdf, none_pdf)
                self.assertNotIn('Page checks', flat(none_pdf))

    def test_the_page_checks_section_and_the_noted_quotes(self):
        snap, pdf = doubled(FACTS)
        text = flat(pdf)
        self.assertIn('PAGE CHECKS', text.upper())
        self.assertIn('Page 2 is a picture of a page. Quotes from it cannot be checked against the file', text)
        self.assertIn('Page 3 is a picture of a page with hidden text behind it, often added by a scanner.', text)
        self.assertIn(f'{physician_report.REVIEW_QUOTE} · Page 2 · not checked: picture of a page', text)
        self.assertIn('Page 3 · checked against hidden text', text)
        self.assertNotIn('Page 1 · not checked', text)  # a typed page's quote is not noted
        self.assertIn(physician_report.REVIEW_QUOTE, text)  # the existing words survive beside the note's
        notes = snap['release_3']['pages']['notes']
        self.assertEqual(sorted(notes), ['L1', 'L2'])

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
        self.assertTrue(notes['L1']['text'].startswith('The quotes for this code come from page 3, a picture of a page '
                                                       'with hidden text behind it, and were not checked'))
        self.assertIn(f'{physician_report.REVIEW_QUOTE} · Page 3 · not checked: page with hidden text', text)
        self.assertNotIn('checked against hidden text', text)  # nothing checked an uncited quote
        self.assertIn('Page 2 · not checked: picture of a page', text)
        self.assertIn('Page 4 · not checked: form fields', text)  # its own page's words, not the line's first kind
        self.assertNotIn('Page 4 · not checked: picture of a page', text)
        self.assertNotIn('Page 4 · not checked: page with hidden text', text)
        self.assertEqual(snap['release_3']['pages']['words'], {
            'L1': {3: 'not checked: page with hidden text'},
            'L2': {2: 'not checked: picture of a page', 4: 'not checked: form fields'},
            'L3': {3: 'not checked: page with hidden text', 4: 'not checked: form fields'}})

    def test_the_report_names_the_pages_notes_as_the_page_does(self):
        snap, _pdf = doubled(FACTS)
        round_ = round_double(codes(), citations={'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
        index = customer.citation_index(round_)
        page_notes = {row['line']: customer.code_json(row, index, None, False, page_facts=FACTS)['page_note']
                      for row in customer.line_rows(round_)}
        self.assertEqual(snap['release_3']['pages']['notes'], {line: note for line, note in page_notes.items() if note})

    def test_a_check_that_did_not_run_says_why_in_the_report(self):
        _snap, pdf = doubled(pagecheck.record({'ok': False, 'error': 'time'}, SHA))
        self.assertIn('The pages could not be checked for pictures or hidden text (the file could not be read in time).',
                      flat(pdf))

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

    def written(self, facts):
        enc = self.encounter()
        round_ = r.write_round(enc, codes=codes(), citations={'L2': [{'text': CITED, 'page': 3, 'source': 'reader'}]})
        Round.objects.filter(pk=round_.pk).update(page_facts=facts)
        return enc

    def post(self, enc, kind=DRAFT, fmt='pdf'):
        answer = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': fmt, 'round': state.latest_round(enc).number}), content_type='application/json')
        return answer.status_code, answer.json()

    def stored_by_release_44(self, enc):
        """A draft of the latest round stored as release 4.4 stored it: its state with no 'pages'."""
        round_ = state.latest_round(enc)
        export = models.ExportArtifact.objects.create(
            encounter=enc, round=round_, kind=DRAFT, fmt=exports.PDF, filename='CPT-Studio-draft-r44.pdf',
            content=b'%PDF-1.4 synthetic\n%%EOF', sha256='0' * 64, created_by=self.reviewer)
        made = customer.report_state(enc.pk)  # no round: what release 4.4's report_state recorded
        self.assertNotIn('pages', made)
        audit.record(self.ws, customer.EXPORT_MADE, encounter=enc, actor=self.reviewer, export=str(export.pk),
                     round=str(round_.pk), number=round_.number, kind=DRAFT, fmt=exports.PDF,
                     **{customer.MADE_FROM: {**made, 'offers': None}})
        return export

    def test_the_state_names_the_check_only_when_the_report_prints_it(self):
        for facts, named in ((FACTS, True), (NOTHING_FOUND, False), (None, False),
                             (pagecheck.record({'ok': False, 'error': 'encrypted'}, SHA), True)):
            with self.subTest(facts=facts and facts.get('error') or bool(facts)):
                enc = self.written(facts)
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
        self.assertEqual(sorted(customer.page_lines(round_, FACTS)), ['L1', 'L2'])
        self.assertNotEqual(mark, pagecheck.report_mark(FACTS))
        with mock.patch.dict(pagecheck.QUOTE_SHORT, {'picture': 'other words'}):
            self.assertNotEqual(customer.page_mark(round_), mark)

    def test_the_mark_never_follows_a_line_notes_sentence_which_the_pdf_never_prints(self):
        # the second refutation (D983, LOW): the mark digested each noted line's sentence, which only the page shows, so
        # a later release rewording a page-only note sentence listed every stored PDF of a warned round as earlier and
        # charged its next request for a copy that prints the same
        enc = self.written(FACTS)
        round_ = state.latest_round(enc)
        mark = customer.page_mark(round_)
        index = customer.citation_index(round_)

        def notes():
            return {row['line']: customer.page_note(row, index, FACTS)['text'] for row in customer.line_rows(round_)
                    if customer.page_note(row, index, FACTS)}

        before = notes()
        self.assertEqual(sorted(before), ['L1', 'L2'])  # L1 uncited on the scan, L2 cited on the hidden text
        reworded = {name: getattr(pagecheck, name).replace('before approving.', 'before you approve.')
                    for name in ('NOTE_UNCHECKED', 'NOTE_HIDDEN', 'NOTE_HIDDEN_MAYBE')}
        with mock.patch.multiple(pagecheck, **reworded):
            after = notes()
            self.assertTrue(all(after[line] != before[line] for line in before))  # the page's words did change...
            self.assertEqual(customer.page_mark(round_), mark)  # ...and the report's mark did not
        self.assertEqual(set(customer.page_lines(round_, FACTS)['L1']), {'possible', 'words'})

    def test_no_other_report_goes_stale(self):
        for facts in (None, NOTHING_FOUND):
            with self.subTest(facts=bool(facts)):
                enc = self.written(facts)
                earlier = self.stored_by_release_44(enc)
                self.assertEqual(listed_reports(self.client, enc), [('draft', True)])
                again, answer = self.post(enc)
                self.assertEqual((again, answer['id']), (200, str(earlier.pk)))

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
            content=b'PK synthetic', sha256='1' * 64, created_by=self.reviewer)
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
        self.assertNotIn('picture of a page', words)
        self.assertNotIn('not checked:', words)
