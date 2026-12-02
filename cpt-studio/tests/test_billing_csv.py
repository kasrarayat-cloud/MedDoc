"""Release 4, lane BS (PLAN 3.5; CONTRACT J3): the practice's account activity as a CSV, GET /api/billing/activity.csv -
the whole ledger in the billing page's words, each amount as -8.00, the month of a row on a monthly bill and the balance
after every other row; every cell a spreadsheet would read as a formula made inert; recorded as member.billing_download
naming the documents whose titles it lists, before it is served. Lane BC's part is played by tests.test_billing_api's
FakeBilling (see that module).

Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import csv
import io
import uuid
from datetime import date
from unittest import mock

from django.test import Client, SimpleTestCase, override_settings

from studio import billing, billing_api, client_contract, models, read_audit
from tests.support import rounds as r
from tests.test_billing_api import S0_7_ALLOWED, S0_7_PHRASE, BillingCase, utc

URL = '/api/billing/activity.csv'
HEADER = ['When', 'What', 'Document', 'Amount', 'On the monthly bill', 'Balance after']
INJECTIONS = ('=HYPERLINK("https://example.invalid","x")', '+1+1', '-2+3', '@SUM(1,2)', '\t=1+1', '\r=1+1', ' =1+1',
              '\n=1+1', ' @x')
# what neutral() makes of each: an apostrophe before it - and a tab, a carriage return or a line feed written as one
# space first (round 3, BS-r3-2-0: a line break inside a cell ends a ';' reader's record there), so the three that
# open with one read "' =1+1"
INERT = {**{cell: "'" + cell for cell in INJECTIONS}, '\t=1+1': "' =1+1", '\r=1+1': "' =1+1", '\n=1+1': "' =1+1"}
# round 3, BS-r3-2-0: display names manage.py provision stores as given - a line break or a tab inside, a formula after
# it - which reach both files in an asker's "asked by" detail (and the console's export in Who)
LINE_BREAK_NAMES = ('Dr. Ann\n=1+1;', 'Dr. Bea\r\n=1+1;', 'Dr. Cy\n\t=1+1;', 'Dr. Di;\t=1+1', 'Dr. Ed\r@SUM(1)')


def table(response) -> list:
    return list(csv.reader(io.StringIO(response.content.decode('utf-8'), newline='')))


# round 2, BS-r2-2-5: a ';' inside a cell opens another cell where a spreadsheet's list separator is ';' (most
# continental European locales), which honours a quote only as a cell's first character
SEMICOLON_TITLES = ("Colonoscopy;=cmd|' /C calc'!A0;note", 'Synthetic note; =1+1;x', 'Synthetic note;+1+1;x',
                    'Synthetic note;-1+1;x', 'Synthetic note;@SUM(1);x', 'Synthetic note;"=1+1&";x',
                    'Synthetic, note;=1+1;x')
LIVE_WHITE = ' \t\r\n\xa0'


def live_when_read_with_semicolons(text) -> list:
    """The cells of ``text`` a spreadsheet would run when it reads the file with ';' as its list separator: Python's csv
    reader splits on ';' and honours a quote only as a field's first character, as such a spreadsheet's open does; a cell
    is live by neutral()'s own standard (its first character one of FORMULA_START, or its first after leading white
    space one of the first four)."""
    found = []
    for row in csv.reader(io.StringIO(text, newline=''), delimiter=';'):
        found += [cell for cell in row if cell and (cell[0] in billing_api.FORMULA_START
                                                    or cell.lstrip(LIVE_WHITE)[:1] in billing_api.FORMULA_START[:4])]
    return found


def records_read(text, delimiter) -> int:
    """How many records a reader splitting ``text`` on ``delimiter`` reads (Python's csv, honouring a quote only as a
    field's first character). Round 4, BS-r4-2-1: a ';' reader that opens a quoted cell at the writer's closing quote -
    a quoted cell whose text ends with ';' - runs it past the record's line break and reads two records as one, which
    live_when_read_with_semicolons never sees; a file read with ';' must give as many records as read with ','."""
    return sum(1 for _row in csv.reader(io.StringIO(text, newline=''), delimiter=delimiter))


# round 4, BS-r4-2-1: cells whose ';' is followed by nothing but white space or quotes, to their end - each gets an
# apostrophe after them, so the cell never ends at a ';' (or a ';' and a quote) where a ';' reader would open a cell at
# the writer's closing quote
ENDS_AT_A_SEMICOLON = {';': ";'", 'Ann Lee, front desk;': "Ann Lee, front desk;'",
                       'Ann "front desk";': 'Ann "front desk";\'', 'x, y; ': "x, y; '", 'x, y;"': 'x, y;"\'',
                       'x, y; "': 'x, y; "\'', 'x, y;\xa0': "x, y;\xa0'", 'x, y;""': 'x, y;""\'',
                       'Thanks, Ann; ;': "Thanks, Ann; ;'"}


class NeutralTests(SimpleTestCase):
    def test_a_cell_starting_with_a_formula_character_is_made_text(self):
        self.assertEqual(set(INERT), set(INJECTIONS))
        for cell in INJECTIONS:
            with self.subTest(cell=cell):
                self.assertEqual(billing_api.neutral(cell), INERT[cell])
        for cell in ('Synthetic note', '8.00', '2026-11', '', None, "'=already text", 'A-b', 'x=1'):
            with self.subTest(cell=cell):
                self.assertEqual(billing_api.neutral(cell), '' if cell is None else cell)

    def test_a_formula_after_a_semicolon_inside_a_cell_is_made_text(self):
        # round 2, BS-r2-2-5: past a ';', and any white space or quote after it, a formula's character gets an
        # apostrophe too; a cell with a ';' and no formula after it is unchanged
        self.assertEqual(billing_api.neutral("Colonoscopy;=cmd|' /C calc'!A0;note"),
                         "Colonoscopy;'=cmd|' /C calc'!A0;note")
        self.assertEqual(billing_api.neutral('x;"=1+1&";y'), 'x;"\'=1+1&";y')
        self.assertEqual(billing_api.neutral('a; =1;b;@c'), "a; '=1;b;'@c")
        self.assertEqual(billing_api.neutral('+1;-2'), "'+1;'-2")  # a cell that opens with one keeps its own apostrophe
        # (';' alone left this list in round 4, BS-r4-2-1: a ';' that ends a cell gets an apostrophe after it)
        for cell in ('Synthetic note; plain;x', 'Synthetic note;x=1;y', 'A-b;c', 'a;b', 'x; ;y', 'x;"y', 'x; y'):
            with self.subTest(cell=cell):
                self.assertEqual(billing_api.neutral(cell), cell)

    def test_a_semicolon_that_ends_a_cell_is_made_text_too(self):
        # round 4, BS-r4-2-1: a quoted cell ending in ';' - "Ann Lee, front desk;" - was written ...,"Ann Lee, front
        # desk;" CR LF, and a ';' reader, honouring a quote only as a cell's first character, opened a cell at the
        # writer's closing quote that ran past the line break into the next record ('\r\n...', live by FORMULA_START,
        # and two records read as one). A ';' followed by nothing but white space or quotes to the cell's end gets the
        # apostrophe a formula after a ';' gets, so the cell after it is never a quoted one; read with ';', every file
        # of such cells, last column or not, holds as many records as read with ',' and no live cell
        for cell, inert in ENDS_AT_A_SEMICOLON.items():
            for row in (['Synthetic', cell], [cell, '8.00']):  # the record's last cell, and a cell before an amount
                with self.subTest(cell=cell, row=row):
                    self.assertEqual(billing_api.neutral(cell), inert)
                    text = billing_api.csv_bytes(('a', 'b'), [[billing_api.neutral(value) if value != '8.00' else value
                                                               for value in row]] * 2 + [['next', 'record']]).decode()
                    self.assertEqual(live_when_read_with_semicolons(text), [])
                    self.assertEqual((records_read(text, ';'), records_read(text, ',')), (4, 4))

    def test_a_line_break_or_a_tab_inside_a_cell_is_written_as_one_space(self):
        # round 3, BS-r3-2-0: a ';' reader honours a quote only as a cell's first character, so a line break inside a
        # quoted cell ends its record there and whatever follows opens the next one; a tab opens a cell neutral() would
        # call live. Every run of them is one space, then the rules above apply; no cell keeps one
        # (round 4, BS-r4-2-1: the three that end with ';' now end with ";'")
        for cell, inert in (('Dr. Ann\n=1+1;', "Dr. Ann =1+1;'"), ('Dr. Bea\r\n=1+1;', "Dr. Bea =1+1;'"),
                            ('Dr. Cy\n\t=1+1;', "Dr. Cy =1+1;'"), ('Dr. Di;\t=1+1', "Dr. Di; '=1+1"),
                            ('x;\tplain', 'x; plain'), ('Dr. Ed\r@SUM(1)', 'Dr. Ed @SUM(1)'), ('a\r\n\r\nb', 'a b'),
                            ('\n\n=1+1', "' =1+1")):
            with self.subTest(cell=cell):
                self.assertEqual(billing_api.neutral(cell), inert)
                self.assertEqual(live_when_read_with_semicolons(billing_api.csv_bytes(('a',), [[billing_api.neutral(cell)]])
                                                               .decode('utf-8')), [])


class ActivityCsvTests(BillingCase):
    def document(self, title):
        return r.f.encounter(self.ws, self.reviewer, title=title)

    def test_the_file_is_the_whole_ledger_as_the_page_words_it(self):
        account = self.account()
        first = self.document('Synthetic note one')
        self.fake.entry(account, billing.PAYMENT, amount=200000, at=utc(2026, 11, 1, 1), paid_by=billing.CHECK,
                        reference='CHK 1001', received_on=date(2026, 11, 1))
        self.fake.charge(account, first, at=utc(2026, 11, 1, 2))
        self.fake.not_charged(account, first, 2, 'stopped', at=utc(2026, 11, 1, 3))
        for number in range(55):  # more than one page of the ledger: the file holds every page
            self.fake.charge(account, self.document(f'Synthetic note {number + 2}'), at=utc(2026, 11, 2, 0, number),
                             on_bill=number == 54, period=date(2026, 11, 1) if number == 54 else None)
        response = self.owner_client.get(URL)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertEqual(response['Content-Disposition'],
                         f'attachment; filename="cpt-studio-billing-{billing_api.utc_today().isoformat()}.csv"')
        self.assertTrue(response.content.endswith(b'\r\n'))
        rows = table(response)
        self.assertEqual(rows[0], HEADER)
        self.assertEqual(len(rows), 1 + 3 + 55)
        self.assertEqual(rows[1], ['2026-11-02T00:54:00Z', 'Document', 'Synthetic note 56', '-8.00', '2026-11', ''])
        self.assertEqual(rows[2], ['2026-11-02T00:53:00Z', 'Document', 'Synthetic note 55', '-8.00', '',
                                   f'{(200000 - 800 * 55) // 100}.00'])
        self.assertEqual(rows[-3:], [
            ['2026-11-01T03:00:00Z', 'Not charged: The coding review was stopped.', 'Synthetic note one', '0.00', '',
             '1992.00'],
            ['2026-11-01T02:00:00Z', 'Document', 'Synthetic note one', '-8.00', '', '1992.00'],
            ['2026-11-01T01:00:00Z', 'Payment received: Check, CHK 1001', '', '2000.00', '', '2000.00']])
        record, = self.billing_reads(read_audit.MEMBER_BILLING_DOWNLOAD)
        named = list(models.Encounter.objects.filter(workspace=self.ws).values_list('pk', flat=True))
        self.assertEqual((record.workspace_id, record.count, len(record.encounter_ids)), (self.ws.pk, 58, 56))
        self.assertEqual(set(record.encounter_ids), {str(pk) for pk in named})
        self.assertEqual(record.encounter_ids[-1], str(first.pk))  # in the order the file lists them

    def test_every_cell_a_spreadsheet_would_run_comes_out_inert_and_every_amount_stays_a_number(self):
        account = self.account()
        for number, title in enumerate(INJECTIONS):
            enc = self.document('placeholder')
            models.Encounter.objects.filter(pk=enc.pk).update(title=title)  # as a stored title may read
            self.fake.charge(account, enc, at=utc(2026, 11, 1, 1, number))
        self.fake.entry(account, billing.BONUS, amount=800, at=utc(2026, 11, 1, 2), reason='goodwill',
                        note='=cmd|"/c calc"!A0')
        self.fake.entry(account, billing.PAYMENT, amount=1, at=utc(2026, 11, 1, 3), paid_by=billing.CHECK,
                        reference='-1 REF 9', received_on=date(2026, 11, 1))
        rows = table(self.owner_client.get(URL))[1:]
        payment, bonus, *charges = rows
        self.assertEqual(payment[1], "Payment received: Check, -1 REF 9")  # starts with a letter: plain text
        self.assertEqual(bonus[1], 'Bonus from CPT Studio: A goodwill bonus. =cmd|"/c calc"!A0')
        self.assertEqual([row[2] for row in charges], [INERT[title] for title in reversed(INJECTIONS)])
        self.assertEqual({row[3] for row in charges}, {'-8.00'})  # amounts are numbers, never prefixed
        for row in rows:  # no cell but the two amounts (Amount, Balance after) opens with a formula's character
            for index, cell in enumerate(row):
                if index not in (3, 5):
                    with self.subTest(cell=cell):
                        self.assertNotIn(cell[:1], billing_api.FORMULA_START)

    def test_no_cell_is_live_when_a_spreadsheet_reads_the_file_with_semicolons(self):
        # round 2, BS-r2-2-5 (V2): read with ';' as its list separator, the file's titles and notes hold no cell a
        # spreadsheet would run - the same bytes the file's own comma reading holds inert
        account = self.account()
        # round 3, BS-r3-2-0: and the titles that open with a line break, and askers named with one inside
        titles = SEMICOLON_TITLES + ('Synthetic note; plain;x',) + tuple(title for title in INJECTIONS if title[0] in '\r\n')
        # round 4, BS-r4-2-1: and quoted cells that end with ';' - a title in the Document column, a note in What
        titles += ('Synthetic, note;', 'Synthetic "quoted" note;')
        for number, title in enumerate(titles):
            enc = self.document('placeholder')
            models.Encounter.objects.filter(pk=enc.pk).update(title=title)
            self.fake.charge(account, enc, at=utc(2026, 11, 1, 1, number))
        self.fake.entry(account, billing.BONUS, amount=800, at=utc(2026, 11, 1, 2), reason='goodwill',
                        note='With our apologies;=1+1')
        self.fake.entry(account, billing.BONUS, amount=800, at=utc(2026, 11, 1, 2, 30), reason='goodwill',
                        note='Thanks, Ann;')
        for name in LINE_BREAK_NAMES:
            asker = r.f.member(self.ws, role=models.Membership.OWNER)
            models.User.objects.filter(pk=asker.pk).update(display_name=name)  # as provision stores it
            asker.refresh_from_db()
            self.fake.request_funds(self.account(), amount_cents=4000, by=asker, client_key=uuid.uuid4())
        response = self.owner_client.get(URL)
        text = response.content.decode('utf-8')
        self.assertEqual(live_when_read_with_semicolons(text), [])
        # round 4, BS-r4-2-1: read with ';', the file holds as many records as read with ',' - no quoted cell a ';'
        # reader opens runs past a line break into the next record
        self.assertEqual(records_read(text, ';'), records_read(text, ','))
        self.assertEqual(records_read(text, ','), 1 + len(titles) + 2 + len(LINE_BREAK_NAMES))
        self.assertIn("Funds requested: $40.00, asked by Dr. Ann =1+1;'", text)  # the control: each name is there, inert
        self.assertIn("Bonus from CPT Studio: A goodwill bonus. Thanks, Ann;'", [row[1] for row in table(response)])
        self.assertIn("Synthetic, note;'", [row[2] for row in table(response)])
        self.assertEqual(text.count('Funds requested: $40.00, asked by Dr. '), len(LINE_BREAK_NAMES))
        self.assertIn("Colonoscopy;'=cmd|' /C calc'!A0;note", text)  # the control: the vector is in the file, inert
        self.assertIn('Synthetic note; plain;x', [row[2] for row in table(response)])  # a plain ';' is left as it was

    def test_a_payment_or_a_refund_in_parts_reads_as_parts_of_one_act_in_the_file(self):
        # round 4, BS-r4-2-0: the file's What reads each part of an act lane BC writes in parts as the page does - what
        # of the act's whole it is and where it went - and its amounts and balances after as before
        self.plant_parts()
        rows = table(self.owner_client.get(URL))[1:]
        self.assertEqual([row[1] for row in rows],
                         [text if detail is None else f'{text}: {detail}' for _kind, text, detail in self.PARTS_READ])
        self.assertEqual([(row[3], row[4], row[5]) for row in rows],
                         [('16.00', '', '25.00'), ('5.00', '', '9.00'), ('3.00', '2026-11', ''),
                          ('-8.00', '2026-11', ''), ('4.00', '', '4.00'), ('8.00', '2026-11', ''),
                          ('8.00', '2026-10', ''), ('-8.00', '2026-11', ''), ('-8.00', '2026-10', '')])

    def test_a_note_or_a_whole_cell_that_opens_with_a_formula_is_inert(self):
        account = self.account()
        enc = self.document('Synthetic note')
        self.fake.charge(account, enc, at=utc(2026, 11, 1, 1))
        with mock.patch.object(billing_api, 'TEXTS', {**billing_api.TEXTS, billing.DOCUMENT_CHARGE: '=Document'}):
            rows = table(self.owner_client.get(URL))
        self.assertEqual(rows[1][1], "'=Document")

    def test_the_download_is_never_refused_for_another_page_build_and_answers_404_while_off(self):
        outdated = Client()
        outdated.defaults.pop(client_contract.WSGI_KEY, None)
        outdated.force_login(self.owner)
        self.assertEqual(outdated.get(URL).status_code, 200)
        with override_settings(BILLING=billing.OFF):
            response = self.owner_client.get(URL)
        self.assertEqual((response.status_code, response.json()), (404, {'error': 'Not found.'}))
        self.assertEqual(len(self.billing_reads(read_audit.MEMBER_BILLING_DOWNLOAD)), 1)

    def test_a_download_that_cannot_be_recorded_answers_503_and_serves_nothing(self):
        account = self.account()
        self.fake.charge(account, self.document('Synthetic secret title'))
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded(read_audit.NOT_RECORDED)):
            response = self.owner_client.get(URL)
        self.assertEqual((response.status_code, response.json()),
                         (503, {'error': read_audit.NOT_RECORDED, 'details': {}}))
        self.assertNotIn(b'secret', response.content)

    def test_a_member_downloads_only_their_own_practices_activity(self):
        account = self.account()
        self.fake.charge(account, self.document('Synthetic practice x note'))
        rows = table(self.client_for(self.outsider).get(URL))
        self.assertEqual(rows, [HEADER])
        self.assertEqual(len(table(self.client_for(self.viewer).get(URL))), 2)  # every member reads it

    def test_the_file_passes_the_denylist(self):
        account = self.account()
        enc = self.document('Synthetic note')
        self.fake.charge(account, enc, at=utc(2026, 11, 1, 1))
        self.fake.set_credit_limit(account, limit_cents=4000, reason='practice_asked', requested_by='Ann', by=None,
                                   nonce=uuid.uuid4())
        text = self.owner_client.get(URL).content.decode('utf-8')
        hits = [hit for hit in self.sc.scan_file(text, self.sc.scan_context(), 'billing.csv', 'csv')
                if hit['severity'] == 'hard']
        self.assertEqual([(hit['id'], hit['where']) for hit in hits],  # S0-7's, until lane RL allows it (BS-r4-2-3)
                         [] if S0_7_ALLOWED else [('credit', 'billing.csv row 2 cell 2')])
        allowed = self.sc.scan_context(allowed=(S0_7_PHRASE,))
        self.assertEqual([hit for hit in self.sc.scan_file(text, allowed, 'billing.csv', 'csv')
                          if hit['severity'] == 'hard'], [])
        self.assertNotIn('Credit,', text.splitlines()[0])
        self.assertNotIn('Debit', text)
