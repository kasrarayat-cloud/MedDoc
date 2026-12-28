"""Release 2's paged lists and search (RELEASE-2-SPEC R2-19, R2-20, R2-16's opens_pdf, R2-24's 409; lane S): GET
/api/encounters?list=documents|queue|recent[&before=<cursor>] serves one page of a list, and POST /api/encounters/search
pages the practice's documents whose row holds the words. Release 1's list_rows is kept here verbatim as the oracle: the
pages of a mixed practice, joined, are its rows in its order, and the queue's pages are its queue - so a page is release
1's row and rule, read a page at a time. Synthetic practices, titles and rows only."""
from __future__ import annotations

import json
import math
import uuid
from datetime import timedelta

from django.db import connection, transaction
from django.db.models import Exists, OuterRef
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import client_contract, customer, models, paging, rate, read_audit, request_meta
from tests.support import coding as f
from tests.test_cux_client_contract import RELEASE_1_BUILD
from tests.test_frontend import PLAIN_STATIC
from tests.test_read_audit import member_client

Round, Revision, SourceFile = models.CodingRound, models.SourceRevision, models.SourceFile
Record = models.AccessRecord
PDF, DOCX, TEXT = customer.PDF, customer.DOCX, customer.TEXT
MIB = 1024 * 1024
LIST = '/api/encounters'


# --- the oracle: release 1's GET /api/encounters (studio/customer.py at 9ee0c85be), verbatim but for corrected dates --

def _with_rounds(queryset):
    return queryset.annotate(has_round=Exists(Round.objects.filter(encounter_id=OuterRef('pk'))))


def release_1_list_rows(membership) -> list:
    """GET /api/encounters: the workspace's encounters, newest first."""
    c = customer
    rows = _with_rounds(c.live(membership.workspace.encounters.select_related('current_revision'))).order_by('-created_at')
    out = []
    for encounter in rows:
        value = c.stored_state(encounter, encounter.has_round)
        given = encounter.user_values if isinstance(encounter.user_values, dict) else {}
        out.append({'id': str(encounter.pk), 'title': encounter.title, 'state': value,
                    'state_label': c.STATE_LABELS.get(value, value),
                    'service_date': given.get('service_date_corrected') or c.service_date(encounter),
                    'insurance': c.insurance(encounter), 'created_at': c.iso(encounter.created_at),
                    'kind': c.document_kind(encounter)})
    return out


def release_1_order(rows) -> list:
    """Release 1's rows in its order made total: created_at descending, then id descending (R2-19: today's order plus a
    tie-break; release 1 left two documents made in one microsecond in no stated order)."""
    stamps = {row['id']: models.Encounter.objects.values_list('created_at', flat=True).get(pk=row['id']) for row in rows}
    return sorted(rows, key=lambda row: (stamps[row['id']], uuid.UUID(row['id'])), reverse=True)


def release_1_queue(rows) -> list:
    """Release 1's Review queue: the page filtered the whole list by its state (app.js inQueue: QUEUE_STATES)."""
    return [row for row in rows if row['state'] in customer.QUEUE_STATES]


def opens_pdf_expected(encounter_id) -> bool:
    """R2-16: the first stored file (customer.original_file's order) is a PDF of at most 1 MiB."""
    first = SourceFile.objects.filter(encounter_id=encounter_id).order_by('uploaded_at', 'pk').first()
    return first is not None and first.media_type == PDF and first.size <= MIB


# --- a mixed practice ----------------------------------------------------------------------------------------------

_files = iter(range(10 ** 9))


def stored_file(encounter, by, media_type, size):
    """A SourceFile row (no bytes are stored: the list reads the row only)."""
    return SourceFile.objects.create(encounter=encounter, original_name=f'synthetic-{next(_files)}.bin',
                                     media_type=media_type, size=size, sha256='0' * 64,
                                     storage_name=f'{encounter.workspace_id}/list-{uuid.uuid4()}', uploaded_by=by)


def revision(encounter, by, kind, source=None):
    number = Revision.objects.filter(encounter=encounter).count() + 1
    rev = Revision.objects.create(encounter=encounter, number=number, kind=kind, source_file=source,
                                  pasted_text='Synthetic pasted note.' if kind == Revision.PASTE else '',
                                  synthetic_attested_by=by, synthetic_attested_at=timezone.now(), created_by=by)
    models.Encounter.objects.filter(pk=encounter.pk).update(current_revision=rev)
    return rev


def coding_round(encounter, rev, stored_state, round_state=Round.DONE):
    number = Round.objects.filter(encounter=encounter).count() + 1
    Round.objects.create(encounter=encounter, revision=rev, number=number, trigger=Round.UPLOAD, context={},
                         state=round_state)
    models.Encounter.objects.filter(pk=encounter.pk).update(state=stored_state)


# Each a shape of document a practice can hold (a list row's every rule meets one): (kind of revision, files as
# (media type, size), a round with the stored state, user_values, a tombstone).
SHAPES = (
    ('upload', [(PDF, 1673)], 'ready', {'service_date': '2026-11-02', 'insurance': 'medicare'}, False),
    ('paste', [], 'awaiting_answer', {'insurance': 'medicaid'}, False),
    ('upload', [(TEXT, 376)], None, {'service_date': '2026-02-29', 'insurance': 'commercial'}, False),  # no round
    ('addendum', [(PDF, 900)], 'needs_review', {}, False),  # an earlier system's addendum, with a file
    ('addendum', [], 'reviewed', {'insurance': 'unknown'}, False),  # and without one
    (None, [], None, {}, False),  # no revision, no file, no round
    (None, [(PDF, 2 * MIB)], 'no_codes', {'service_date': '2024-02-29'}, False),  # a PDF over 1 MiB
    ('upload', [(PDF, MIB)], 'reviewed', {'service_date': '2026-11-06', 'service_date_corrected': '2026-10-30',
                                          'insurance': 'medicare'}, False),  # exactly 1 MiB; its date corrected since
    ('upload', [(PDF, MIB + 1)], 'ready', {}, False),
    ('upload', [(DOCX, 2484)], 'needs_review', {'service_date': '2026-11-09', 'service_date_corrected': '',
                                                'insurance': 'commercial'}, False),  # an empty correction is none
    ('upload', [(TEXT, 300), (PDF, 1200)], 'processing', {}, False),  # the first file is the text
    ('upload', [(PDF, 1200), (TEXT, 300)], 'stopped', {'service_date_corrected': '2026-11-12', 'insurance': 'medicaid'},
     False),  # a date its first coding did not have
    ('paste', [], 'failed', ['service_date', '2026-11-02'], False),  # user_values that are not an object
    ('paste', [], 'ready', 'a string', False),
    ('upload', [(PDF, 1673)], 'awaiting_answer', {'service_date': 20261106, 'insurance': 5}, False),
    ('paste', [], 'needs_review', {'service_date': '', 'insurance': 'MEDICARE'}, False),
    ('upload', [(PDF, 1673)], 'ready', {'service_date': '2026-11-02'}, True),  # a tombstone
    ('paste', [], None, {'insurance': None, 'service_date': None}, True),  # another
    ('upload', [(PDF, 1673)], 'no round: ready', {'insurance': 'medicare'}, False),  # a queue state, no round: earlier
    # D572: the specialty check's two states, a stop waiting for the practice's choice and not coded by its choice
    ('upload', [(PDF, 1673)], 'other_specialty', {'service_date': '2026-11-02', 'insurance': 'medicare'}, False),
    ('paste', [], 'not_coded', {'insurance': 'commercial'}, False),
)


def mixed_practice(ws, by, count, *, title='Synthetic list note'):
    """``count`` live documents of ``ws``, made one after another (each its own created_at), cycling through SHAPES -
    and among them the tombstones the cycle reaches, destroyed as a disposal leaves them. The live ones, newest first."""
    made, index = [], -1
    while len(made) < count:
        index += 1
        kind, files, stored, values, tombstone = SHAPES[index % len(SHAPES)]
        enc = models.Encounter.objects.create(workspace=ws, title=f'{title} {index:04d}', created_by=by,
                                              user_values=values)
        sources = [stored_file(enc, by, media_type, size) for media_type, size in files]
        rev = revision(enc, by, kind, sources[0] if sources and kind == 'upload' else None) if kind else None
        if stored is not None and stored.startswith('no round: '):  # a stored state, and no coding round
            models.Encounter.objects.filter(pk=enc.pk).update(state=stored.removeprefix('no round: '))
        elif stored is not None:
            if rev is None:
                rev = Revision.objects.create(encounter=enc, number=1, kind=Revision.ADDENDUM, synthetic_attested_by=by,
                                              synthetic_attested_at=timezone.now(), created_by=by)  # not current
            coding_round(enc, rev, stored)
        if tombstone:
            models.Encounter.objects.filter(pk=enc.pk).update(destroyed_at=timezone.now(), title='', state='destroyed')
        else:
            made.append(enc)
    return made[::-1]


def membership_of(user):
    return models.Membership.objects.select_related('workspace', 'workspace__category').get(user=user)


@override_settings(STORAGES=PLAIN_STATIC)
class ListCase(TestCase):
    def setUp(self):
        self.ws = f.workspace('Synthetic list practice')
        self.reviewer = f.member(self.ws)
        self.member = member_client(self.reviewer)
        self.other_ws = f.workspace('Synthetic other practice')
        self.outsider = f.member(self.other_ws)

    def page(self, which=None, before=None, client=None, status=200):
        query = '&'.join(part for part in (f'list={which}' if which else '', f'before={before}' if before else '')
                         if part)
        answer = (client or self.member).get(LIST + (f'?{query}' if query else ''))
        self.assertEqual(answer.status_code, status, answer.content[:300])
        self.assertEqual(answer['Cache-Control'], 'no-store')
        return answer.json()

    def walk(self, which='documents', client=None):
        """Every page of a list, in order: (rows joined, the pages)."""
        pages, before = [], None
        while True:
            page = self.page(which, before, client)
            pages.append(page)
            before = page['next']
            if before is None:
                return [row for item in pages for row in item['encounters']], pages
            self.assertLessEqual(len(pages), 200)


class PagedListTests(ListCase):
    """R2-19: over a mixed practice of 0, 1, 50, 51 and 117 documents, the pages joined are release 1's rows - every key
    but opens_pdf, in its order - and the queue's pages its queue."""

    def check(self, count):
        made = mixed_practice(self.ws, self.reviewer, count)
        oracle = release_1_order(release_1_list_rows(membership_of(self.reviewer)))
        self.assertEqual([row['id'] for row in oracle], [str(enc.pk) for enc in made])
        joined, pages = self.walk()
        self.assertEqual([{key: value for key, value in row.items() if key != 'opens_pdf'} for row in joined], oracle)
        self.assertEqual([row['opens_pdf'] for row in joined], [opens_pdf_expected(row['id']) for row in joined])
        self.assertEqual([len(page['encounters']) for page in pages],
                         [50] * (len(oracle) // 50) + ([len(oracle) % 50] if len(oracle) % 50 or not oracle else []))
        self.assertEqual(pages[0]['total'], len(oracle))  # exact on the first page
        self.assertTrue(all(page['total'] is None for page in pages[1:]))  # null on a later page
        queue, queue_pages = self.walk('queue')
        self.assertEqual([{key: value for key, value in row.items() if key != 'opens_pdf'} for row in queue],
                         release_1_queue(oracle))
        self.assertEqual(queue_pages[0]['total'], len(release_1_queue(oracle)))
        recent = self.page('recent')
        self.assertEqual((recent['encounters'], recent['next'], recent['total']), (joined[:5], None, None))
        session = self.member.get('/api/session').json()['counts']
        # release 4 (lane SV; CONTRACT J7): and the documents by the state each row shows
        self.assertEqual(session, {'documents': len(oracle), 'queue': len(release_1_queue(oracle)),
                                   'states': {name: sum(row['state'] == name for row in oracle)
                                              for name in customer.COUNT_STATES}})
        return oracle

    def test_no_documents(self):
        self.check(0)
        self.assertEqual(self.page(), {'encounters': [], 'next': None, 'total': 0, 'workspace': str(self.ws.pk)})

    def test_one_document(self):
        self.check(1)

    def test_fifty_documents_are_one_page(self):
        self.assertEqual(len(self.check(50)), 50)
        self.assertIsNone(self.page()['next'])

    def test_fifty_one_documents_are_two_pages(self):
        self.assertEqual(len(self.check(51)), 51)
        self.assertEqual(len(self.page(before=self.page()['next'])['encounters']), 1)

    def test_one_hundred_and_seventeen_documents(self):
        self.assertEqual(len(self.check(117)), 117)
        self.assertTrue(models.Encounter.objects.filter(workspace=self.ws, destroyed_at__isnull=False).exists())

    def test_every_shape_was_listed(self):
        oracle = self.check(len(SHAPES) * 3)
        self.assertEqual({row['kind'] for row in oracle}, {'upload', 'paste'})
        self.assertEqual({row['state'] for row in oracle} - {'earlier'}, set(customer.state.LABELS))
        self.assertIn('earlier', {row['state'] for row in oracle})
        self.assertEqual({row['service_date'] for row in oracle}, {None, '2026-11-02', '2026-02-29', '2024-02-29',
                                                                    '2026-10-30', '2026-11-09', '2026-11-12'})
        joined, _pages = self.walk()
        self.assertEqual({row['opens_pdf'] for row in joined}, {True, False})

    def test_two_documents_made_in_one_microsecond_across_a_page_edge_appear_once_each(self):
        made = mixed_practice(self.ws, self.reviewer, 60)
        moment = timezone.now() - timedelta(days=1)
        tied = made[49:51]  # the last row of page one and the first of page two
        models.Encounter.objects.filter(pk__in=[enc.pk for enc in tied]).update(created_at=moment)
        newer = made[:49]
        for offset, enc in enumerate(reversed(newer)):
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=moment + timedelta(seconds=offset + 1))
        for offset, enc in enumerate(made[51:]):
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=moment - timedelta(seconds=offset + 1))
        joined, pages = self.walk()
        ids = [row['id'] for row in joined]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {str(enc.pk) for enc in made})
        edge = sorted((str(enc.pk) for enc in tied), key=uuid.UUID, reverse=True)
        self.assertEqual([pages[0]['encounters'][-1]['id'], pages[1]['encounters'][0]['id']], edge)  # id breaks the tie
        self.assertEqual(ids, [row['id'] for row in release_1_order(release_1_list_rows(membership_of(self.reviewer)))])

    def test_a_tie_of_six_across_the_page_edge_keeps_the_id_order_whatever_the_plan(self):
        # the order is created_at, then id: with the index (which holds both) and without it - a sequential scan and a
        # sort, where rows of one created_at come in no order of their own - the pages are the same, each row once
        made = mixed_practice(self.ws, self.reviewer, 47)
        moment = timezone.now() - timedelta(days=1)
        for offset, enc in enumerate(reversed(made)):
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=moment + timedelta(seconds=offset + 1))
        tied = [models.Encounter.objects.create(id=uuid.UUID(int=index + 1), workspace=self.ws, created_by=self.reviewer,
                                                title=f'Synthetic tied note {index}') for index in range(6)]
        models.Encounter.objects.filter(pk__in=[enc.pk for enc in tied]).update(created_at=moment)  # rows 48 to 53
        expected = [str(enc.pk) for enc in made] + [str(enc.pk) for enc in reversed(tied)]
        for plan in ('the index', 'a sort'):
            with self.subTest(plan=plan):
                with connection.cursor() as cursor:
                    for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                        cursor.execute(f'SET {name} = {"on" if plan == "the index" else "off"}')
                try:
                    joined, pages = self.walk()
                finally:
                    with connection.cursor() as cursor:
                        for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                            cursor.execute(f'RESET {name}')
                self.assertEqual([row['id'] for row in joined], expected)
                self.assertEqual([len(page['encounters']) for page in pages], [50, 3])

    def test_tombstones_never_appear_in_any_list_or_page(self):
        made = mixed_practice(self.ws, self.reviewer, 120)
        gone = set(models.Encounter.objects.filter(workspace=self.ws, destroyed_at__isnull=False)
                   .values_list('pk', flat=True))
        self.assertTrue(gone)
        for which in ('documents', 'queue', 'recent'):
            joined, _pages = self.walk(which) if which != 'recent' else (self.page('recent')['encounters'], None)
            self.assertFalse({str(pk) for pk in gone} & {row['id'] for row in joined}, which)
        self.assertEqual(self.page()['total'], len(made))

    def test_another_practices_cursor_shows_only_ones_own_rows(self):
        mine = mixed_practice(self.ws, self.reviewer, 70)
        theirs = mixed_practice(self.other_ws, self.outsider, 70, title='Synthetic other note')
        outsider = member_client(self.outsider)
        their_cursor = self.page(client=outsider)['next']
        self.assertIsNotNone(their_cursor)
        shown = self.page(before=their_cursor)['encounters']
        self.assertTrue(shown)
        self.assertLessEqual({row['id'] for row in shown}, {str(enc.pk) for enc in mine})
        self.assertFalse({row['id'] for row in shown} & {str(enc.pk) for enc in theirs})

    def test_a_row_with_a_round_whose_stored_state_is_none_of_todays_is_drawn_computed_and_left_out_of_the_queue(self):
        # R2-19's recorded risk: release 1 drew it computed and the page's queue read that state; the queue list reads
        # the stored state (the app phase recomputes every stored state at each install: none exists afterwards)
        enc = f.encounter(self.ws, self.reviewer, title='Synthetic note with an old stored state')
        rev = revision(enc, self.reviewer, 'paste')
        Round.objects.create(encounter=enc, revision=rev, number=1, trigger=Round.UPLOAD, context={}, state=Round.DONE,
                             codes=[{'line': 'L1', 'code': '45385', 'status': 'ready'}])
        models.Encounter.objects.filter(pk=enc.pk).update(state='ready_for_review')
        (row,) = self.page()['encounters']
        self.assertEqual((row['state'], row['state_label']), ('ready', 'Ready for approval'))  # computed, as release 1
        self.assertEqual(row, {**release_1_list_rows(membership_of(self.reviewer))[0], 'opens_pdf': False})
        self.assertEqual(self.page('queue')['encounters'], [])


class OpensPdfTests(ListCase):
    def test_opens_pdf_is_true_exactly_for_a_first_file_that_is_a_pdf_of_at_most_one_mib(self):
        cases = {(PDF, 1): True, (PDF, MIB): True, (PDF, MIB + 1): False, (TEXT, 10): False, (DOCX, 10): False,
                 (PDF + ';x', 10): False}
        made = {}
        for (media_type, size), expected in cases.items():
            enc = f.encounter(self.ws, self.reviewer, title=f'Synthetic {media_type} {size}')
            revision(enc, self.reviewer, 'upload', stored_file(enc, self.reviewer, media_type, size))
            made[str(enc.pk)] = expected
        second = f.encounter(self.ws, self.reviewer, title='Synthetic text then a PDF')
        revision(second, self.reviewer, 'upload', stored_file(second, self.reviewer, TEXT, 10))
        stored_file(second, self.reviewer, PDF, 10)
        made[str(second.pk)] = False  # only the first file counts, as customer.original_file reads it
        pasted = f.encounter(self.ws, self.reviewer, title='Synthetic paste')
        revision(pasted, self.reviewer, 'paste')
        made[str(pasted.pk)] = False
        rows = self.page()['encounters']
        self.assertEqual({row['id']: row['opens_pdf'] for row in rows}, made)
        self.assertTrue(all(type(row['opens_pdf']) is bool for row in rows))


class ListErrorTests(ListCase):
    def test_an_unknown_list_or_an_unreadable_cursor_answers_400_and_records_nothing(self):
        made = mixed_practice(self.ws, self.reviewer, 60)
        good = self.page()['next']
        position = paging.parse(good)
        undashed = f'{good.split("~")[0]}~{position[1].hex}'  # the same position, not written as the API writes it
        unknown = {'error': 'That list is not available.', 'details': {}}
        unreadable = {'error': 'That part of the list could not be read. Open the list again.', 'details': {}}
        before = Record.objects.count()
        for query, said in (('list=everything', unknown), ('list=', unknown), ('list=Documents', unknown),
                            ('list=documents&list=queue', unknown), ('list=search', unknown),
                            ('before=yesterday', unreadable), ('before=', unreadable), (f'before={undashed}', unreadable),
                            ('before=20261126T101500.123456Z~0b7f3a52', unreadable),
                            ('before=20261332T101500.123456Z~0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17', unreadable),
                            (f'list=recent&before={good}', unreadable), (f'before={good}&before={good}', unreadable)):
            with self.subTest(query=query):
                answer = self.member.get(f'{LIST}?{query}')
                self.assertEqual((answer.status_code, answer.json()), (400, said))
        self.assertEqual(Record.objects.count(), before)
        self.assertFalse(models.RateWindow.objects.filter(scope='list.member').exists())  # refused before the limit
        self.assertEqual(len(self.page(before=good)['encounters']), len(made) - 50)  # the control: the cursor reads

    def test_head_and_other_methods_serve_nothing(self):
        mixed_practice(self.ws, self.reviewer, 3)
        before = Record.objects.count()
        for method in ('head', 'put', 'delete'):
            with self.subTest(method=method):
                self.assertEqual(getattr(self.member, method)(LIST).status_code, 405)
        self.assertEqual(Record.objects.count(), before)


class OutdatedPageTests(ListCase):
    def test_release_1s_page_is_told_to_reload_on_every_list_call_before_any_read(self):
        # R2-24: a page of release 1 left open across the switch would read a page as the whole list: each list call,
        # a later page, and the search are answered 409 client_outdated, reading and recording nothing
        mixed_practice(self.ws, self.reviewer, 60)
        cursor = self.page()['next']
        old = member_client(self.reviewer, **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        before = (Record.objects.count(), models.RateWindow.objects.count())
        for path in (LIST, f'{LIST}?list=documents', f'{LIST}?list=queue', f'{LIST}?list=recent',
                     f'{LIST}?list=documents&before={cursor}', f'{LIST}?before={cursor}'):
            with self.subTest(path=path):
                answer = old.get(path)
                self.assertEqual((answer.status_code, answer.json()), (409, client_contract.OUTDATED))
        self.assertEqual((Record.objects.count(), models.RateWindow.objects.count()), before)


# --- statements: constant in the practice's size (C1, D-R2-26) --------------------------------------------------------

def is_states_count(sql) -> bool:
    """Whether ``sql`` is the session's counts by state (release 4, lane SV; customer.state_counts): a whole practice's
    documents counted by state - an exact count of a whole list, as the two COUNT(*)s are."""
    return (sql.startswith('SELECT "studio_encounter"."state" AS "state", CASE WHEN') and 'AS "no_round"' in sql
            and 'COUNT("studio_encounter"."id")' in sql and 'GROUP BY' in sql and '"studio_codinground"' in sql)


def bulk_practice(ws, by, count, *, queue_every=3):
    """``count`` documents of ``ws`` made in bulk - one in ``queue_every`` with a coding round and a stored queue state,
    a quarter with a PDF - each its own created_at, for the statement counts and the plans."""
    now = timezone.now()
    encounters = models.Encounter.objects.bulk_create(
        [models.Encounter(workspace=ws, title=f'Synthetic bulk note {n}', created_by=by,
                          state='ready' if n % queue_every == 0 else ('reviewed', 'needs_review')[n % 2])
         for n in range(count)], batch_size=2000)
    for offset, enc in enumerate(encounters):
        enc.created_at = now - timedelta(seconds=offset)
    models.Encounter.objects.bulk_update(encounters, ['created_at'], batch_size=2000)
    revisions = Revision.objects.bulk_create(
        [Revision(encounter=enc, number=1, kind=Revision.UPLOAD if n % 4 == 0 else Revision.PASTE,
                  synthetic_attested_by=by, synthetic_attested_at=now, created_by=by)
         for n, enc in enumerate(encounters)], batch_size=2000)
    for enc, rev in zip(encounters, revisions):
        enc.current_revision = rev
    models.Encounter.objects.bulk_update(encounters, ['current_revision'], batch_size=2000)
    Round.objects.bulk_create([Round(encounter=enc, revision=rev, number=1, trigger=Round.UPLOAD, context={},
                                     state=Round.DONE) for n, (enc, rev) in enumerate(zip(encounters, revisions))
                               if n % queue_every == 0], batch_size=2000)
    SourceFile.objects.bulk_create([SourceFile(encounter=enc, original_name='synthetic.pdf', media_type=PDF, size=4448,
                                               sha256='0' * 64, storage_name=f'{ws.pk}/bulk-{uuid.uuid4()}',
                                               uploaded_by=by)
                                    for n, enc in enumerate(encounters) if n % 4 == 0], batch_size=2000)
    return encounters


def rows_counted(*more):
    """For a class that makes thousands of rows in its one open transaction: an autovacuum that passes meanwhile sees none
    of them and tells the planner that the tables are empty. A page's read takes seconds then, with addenda over 20."""
    with connection.cursor() as cursor:
        for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'studio_sourcerevision', *more):
            cursor.execute(f'ANALYZE {table}')


@override_settings(STORAGES=PLAIN_STATIC)
class ListStatementTests(TestCase):
    """C1: a first or a later list page is at most 13 statements per request, the same at 51 documents as at 5,000 (one
    page and more); the list builder's own (customer.list_page) at most 4. Release 1's list request took 10."""

    @classmethod
    def setUpTestData(cls):
        cls.small_ws, cls.large_ws = f.workspace('Synthetic small practice'), f.workspace('Synthetic large practice')
        cls.small_user, cls.large_user = f.member(cls.small_ws), f.member(cls.large_ws)
        bulk_practice(cls.small_ws, cls.small_user, 51, queue_every=1)  # every one waiting: the queue has a page too
        bulk_practice(cls.large_ws, cls.large_user, 5000, queue_every=1)

    def statements(self, client, path):
        with CaptureQueriesContext(connection) as seen:
            answer = client.get(path)
        self.assertEqual(answer.status_code, 200, answer.content[:200])
        return len(seen.captured_queries), answer.json()

    def builder(self, user, which, before=None):
        membership = membership_of(user)
        with CaptureQueriesContext(connection) as seen:
            customer.list_page(membership, which, before)
        return len(seen.captured_queries)

    def test_each_page_is_the_same_number_of_statements_at_51_and_5000_documents(self):
        counted = {}
        for name, user in (('small', self.small_user), ('large', self.large_user)):
            client = member_client(user)
            first, page = self.statements(client, f'{LIST}?list=documents')
            later, _ = self.statements(client, f'{LIST}?list=documents&before={page["next"]}')
            queue, queued = self.statements(client, f'{LIST}?list=queue')
            recent, _ = self.statements(client, f'{LIST}?list=recent')
            counted[name] = {'first': first, 'later': later, 'queue': queue, 'recent': recent,
                             'builder first': self.builder(user, 'documents'),
                             'builder later': self.builder(user, 'documents', page['next']),
                             'builder queue': self.builder(user, 'queue'),
                             'builder recent': self.builder(user, 'recent')}
        self.assertEqual(counted['small'], counted['large'])
        for key, value in counted['large'].items():
            with self.subTest(statements=key):
                self.assertLessEqual(value, 4 if key.startswith('builder') else 13)
        self.assertEqual(counted['large']['builder first'], 4)  # its rows, rounds, files and the COUNT (more follow)
        self.assertEqual(counted['large']['builder later'], 3)  # no COUNT on a later page

    def test_a_whole_list_on_its_first_page_pays_no_count(self):
        ws = f.workspace('Synthetic fifty practice')
        user = f.member(ws)
        bulk_practice(ws, user, 50)
        self.assertEqual(self.builder(user, 'documents'), 3)
        count, page = self.statements(member_client(user), LIST)
        self.assertEqual((page['next'], page['total'], len(page['encounters'])), (None, 50, 50))
        self.assertLessEqual(count, 12)


class ListPlanTests(TestCase):
    """At 20,000 documents (one practice of 2,000 among them: a minority of the table), each statement of a list page and
    of the session reads an index - the documents page studio_enc_ws_time, the queue page studio_enc_ws_queue - and
    never scans studio_encounter, studio_codinground or studio_sourcefile, the COUNTs included (here, a practice of 2,000
    among 20,000; D-R2-37 holds a whole list's COUNT to its time, not to an index: a practice nearer half the table may
    be read whole until VACUUM, and PlanAtEighteenThousandTests holds the practice that is most of the table).
    tests/test_r1_repair_s.py reads the reads page the same way."""

    @classmethod
    def setUpTestData(cls):
        cls.ws = f.workspace('Synthetic planned practice')
        cls.user = f.member(cls.ws)
        bulk_practice(cls.ws, cls.user, 2000)
        others = f.workspace('Synthetic other practices')
        bulk_practice(others, f.member(others), 18000)
        with connection.cursor() as cursor:
            for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'studio_sourcerevision'):
                cursor.execute(f'ANALYZE {table}')

    def plans(self, which, before=None):
        membership = membership_of(self.user)
        with CaptureQueriesContext(connection) as seen:
            page = customer.list_page(membership, which, before)
        found = []
        for item in seen.captured_queries:
            with connection.cursor() as cursor:
                cursor.execute('EXPLAIN ' + item['sql'])
                found.append((item['sql'], '\n'.join(row[0] for row in cursor.fetchall())))
        return page, found

    def test_every_statement_of_a_list_page_reads_an_index(self):
        self.assertEqual(models.Encounter.objects.count(), 20000)
        page, _ = self.plans('documents')
        for which, before, index in (('documents', None, 'studio_enc_ws_time'), ('queue', None, 'studio_enc_ws_queue'),
                                     ('documents', page['next'], 'studio_enc_ws_time')):
            with self.subTest(list=which, later=before is not None):
                _page, found = self.plans(which, before)
                self.assertEqual(len(found), 3 + (before is None))
                rows_sql, rows_plan = found[0]
                self.assertIn('LIMIT 51', rows_sql)
                self.assertIn(index, rows_plan)
                if which == 'documents':  # the flags are read apart, over the page's ids - never in the rows' statement
                    self.assertNotIn('studio_codinground', rows_sql)
                    self.assertNotIn('studio_sourcefile', rows_sql)
                for sql, plan in found:  # the rows, their rounds, their files and the first page's COUNT
                    for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile'):
                        self.assertNotIn(f'Seq Scan on {table}', plan, (sql[:120], plan[:1500]))

    def test_the_sessions_two_counts_read_an_index(self):
        membership = membership_of(self.user)
        with CaptureQueriesContext(connection) as seen:
            counts = customer.session_json(self.user, membership)['counts']
        # one in three waits, with its round; release 4 (lane SV; CONTRACT J7): the others have none, so they show as
        # earlier, and the counts by state are one statement more, which reads an index as the two counts do
        self.assertEqual(counts, {'documents': 2000, 'queue': 667, 'states': {
            **dict.fromkeys(customer.COUNT_STATES, 0), 'ready': 667, 'earlier': 1333}})
        statements = [item['sql'] for item in seen.captured_queries]
        self.assertEqual(sum(sql.startswith('SELECT COUNT(*)') for sql in statements), 2)
        self.assertEqual(sum(is_states_count(sql) for sql in statements), 1)
        for sql in statements:
            with connection.cursor() as cursor:
                cursor.execute('EXPLAIN ' + sql)
                plan = '\n'.join(row[0] for row in cursor.fetchall())
            for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile'):
                self.assertNotIn(f'Seq Scan on {table}', plan, (sql[:120], plan[:1500]))


# --- the search (R2-20) --------------------------------------------------------------------------------------------

import base64  # noqa: E402 - this section's own imports
import contextlib  # noqa: E402
import io  # noqa: E402
import logging  # noqa: E402
import random  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import urllib.parse  # noqa: E402
from importlib import import_module  # noqa: E402
from pathlib import Path  # noqa: E402
from unittest import mock  # noqa: E402

from django.conf import settings  # noqa: E402
from django.contrib.sessions.models import Session  # noqa: E402

SEARCH = '/api/encounters/search'
# Every table a read, an event, a limit or a session writes, which a search's words must never reach (integrated
# refutation round 1, phileak-0 and phileak-2: the whole row of each, never only its free-text fields).
SEARCH_MARKER_TABLES = (models.AccessRecord, models.AccessRecordRepeat, models.SecurityEvent, models.AuditEvent,
                        models.RateWindow, models.SessionAccountLink)


def search_marker_forms(word: str) -> set:
    """Every form of ``word`` a no-leak guard looks for (integrated refutation round 1, phileak-0), as the bench's
    markerForms reads a marker (ops/bench/bench.cjs, records[4]): the word as typed and case-folded, and its base64 and
    base64url cores at the three byte alignments (the characters the word's bytes alone decide, wherever it starts)."""
    forms = {word, word.casefold()}
    data = word.encode('utf-8')
    for pad in range(3):
        encoded = base64.b64encode(b'\0' * pad + data).decode('ascii')
        core = encoded[-(-pad * 4 // 3):(pad + len(data)) * 4 // 3]
        forms |= {core, core.replace('+', '-').replace('/', '_')}
    return forms


UUID_SHAPE = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'


def answer_retry(answer) -> int:
    """A 429's whole seconds to wait, as its body and its Retry-After give them (the same number)."""
    seconds = answer.json()['retry_after']
    assert isinstance(seconds, int) and 0 < seconds <= 60 and answer['Retry-After'] == str(seconds), answer.items()
    return seconds


def search_answer_headers(answer, sign_in) -> dict:
    """The headers a search's answer carries, every one with its fixed value or an id (the sign-in reference)."""
    from studio import access
    return {'Content-Type': 'application/json', 'Content-Length': str(len(answer.content)), 'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'same-origin', 'Content-Security-Policy': access.SecurityHeadersMiddleware.CSP,
            'X-Frame-Options': 'DENY', 'Cross-Origin-Opener-Policy': 'same-origin', 'Vary': 'Cookie',
            'Permissions-Policy': 'camera=(), microphone=(), geolocation=()', 'X-Robots-Tag': 'noindex, nofollow',
            'X-CPT-Actor': str(sign_in)}


def every_row() -> dict:
    """Every row of every table the project and Django keep, read through each model's base manager: {table: {pk: {column:
    value}}} - what a search's closed-world check compares as a whole (integrated refutation round 2, I2-3)."""
    from django.apps import apps
    rows = {}
    for model in apps.get_models(include_auto_created=True):
        pk = model._meta.pk.attname
        rows[model._meta.db_table] = {str(row[pk]): row for row in model._base_manager.values()}
    return rows


def rows_changed(before, after) -> dict:
    """{table: {'added': [row], 'removed': [row], 'changed': [(pk, {column: (before, after)})]}} for each table whose rows
    are not what they were: rows added, rows gone, and every column that moved."""
    out = {}
    for table in sorted(set(before) | set(after)):
        old, new = before.get(table, {}), after.get(table, {})
        added = [new[key] for key in sorted(set(new) - set(old))]
        removed = [old[key] for key in sorted(set(old) - set(new))]
        changed = [(key, {column: (old[key].get(column), new[key][column]) for column in new[key]
                          if old[key].get(column) != new[key][column]})
                   for key in sorted(set(old) & set(new)) if old[key] != new[key]]
        if added or removed or changed:
            out[table] = {'added': added, 'removed': removed, 'changed': changed}
    return out


def search_marker_hits(texts, words) -> list:
    """[(form, the text's index)] of every form of each of ``words`` in ``texts``: each text read as it is and percent-
    and plus-decoded; the word's own forms matched case-folded, a base64 core as written (its case is its content)."""
    hits = []
    for index, text in enumerate(texts):
        readings = {text, urllib.parse.unquote_plus(text)}
        folded = {reading.casefold() for reading in readings}
        for word in words:
            plain = {word, word.casefold()}
            for form in sorted(search_marker_forms(word)):
                if (form in plain and any(form.casefold() in reading for reading in folded)) or \
                        (form not in plain and any(form in reading for reading in readings)):
                    hits.append((form, index))
    return hits
ROW_TEXT = Path(settings.BASE_DIR) / 'tests' / 'frontend' / 'row_text.cjs'
LOWER_TABLE = Path(settings.BASE_DIR) / 'tests' / 'frontend' / 'lower_table.cjs'
# Awkward rows (R2-20's property test): titles a browser and PostgreSQL may lower-case or trim differently, SQL's own
# characters, ligatures, emoji, JavaScript's white space at either end, the longest title; dates that are and are not a
# calendar date the page reads; insurance and user_values of every odd shape.
AWKWARD_TITLES = ['Synthetic EGD report', 'ÉCHO Müller', 'straße 12', 'ΑΣΚΛΗΠΙΟΣ σημείωση', 'İstanbul note',
                  'ÅNGSTRÖM', 'KKelvin', 'a%b_c\\d', "O'Neil <b>&amp; \"quoted\" `tick`", '  ', '', '﻿BOM title﻿',
                  'polyp', 'x' * 160, 'Ready for approval copy', 'note 2026-11-06', 'ﬁne ligature', 'ＦＵＬＬ', 'tab\tinside',
                  'emoji 🙂 note', 'naïve Café', 'ǅ title', 'Ω Ohm', 'ſ long s', 'ŉ', 'ΰ', 'Ⅷ roman', 'Ⓐ circled',
                  '　ideographic ', '᠎mongolian᠎', 'Σ', 'όροςΣ', 'i̇ dotted', "'; DROP TABLE x; --"]
AWKWARD_DATES = ['2026-11-06', '2026-02-28', '2024-02-29', '2026-02-29', '2026-02-30', '2026-04-31', '2026-12-31',
                 '1999-01-01', '0099-01-01', '0100-01-01', '0001-01-01', '2000-02-29', '1900-02-29', '20261106',
                 '2026-W45-5', 'not a date', '', None, 20261106, {'a': 1}, ' 2026-11-06', '2026-11-06 ', '2026-13-01',
                 '2026-00-10', '2026-10-00', '٢٠٢٦-١١-٠٦', '9999-12-31', '2026-11-6', '2026-11-06\n', '1000-10-10']
AWKWARD_INSURANCE = ['medicare', 'medicaid', 'commercial', 'unknown', None, 'MEDICARE', 5, 'other', ['medicare']]


def awkward_practice(ws, by, count, seed=20261126):
    """``count`` live documents of every awkward shape (and a few tombstones), made one after another; one pasted text in
    two is a note signed in Dictation, with its round and its link, as the hand-over writes them, and one such note in
    two has a signed addendum."""
    from dictation import models as dictation_models
    from tests import dictation_support
    chance, pastes = random.Random(seed), 0
    states = list(customer.state.LABELS)
    for index in range(count + count // 20):
        values = {}
        if chance.random() < .9:
            values['service_date'] = chance.choice(AWKWARD_DATES)
        if chance.random() < .9:
            values['insurance'] = chance.choice(AWKWARD_INSURANCE)
        if chance.random() < .04:
            values = chance.choice([[], 'text', 5, ['service_date']])
        elif index % 4 == 0:  # every one of them as a corrected date too: once beside a first date that shows, then
            values['service_date_corrected'] = AWKWARD_DATES[index // 4 % len(AWKWARD_DATES)]  # beside whatever it is
            if index // 4 < len(AWKWARD_DATES):
                values['service_date'] = '2026-11-09'
        title = (chance.choice(AWKWARD_TITLES) + chance.choice(['', '', f' {index}', ' up', ' P']))[:160]
        enc = models.Encounter.objects.create(workspace=ws, title=title, created_by=by, user_values=values)
        kind = chance.choice(['upload', 'paste', 'addendum', None])
        source = stored_file(enc, by, PDF, 1673) if chance.random() < .4 else None
        rev = revision(enc, by, kind, source if kind == 'upload' else None) if kind else None
        pastes += kind == 'paste'
        dictated = kind == 'paste' and pastes % 2 == 0
        if rev is not None and (chance.random() < .7 or dictated):
            coding_round(enc, rev, chance.choice(states))
        if dictated:
            signed = dictation_support.dictation(membership_of(by), state=dictation_models.Dictation.SIGNED)
            dictation_support.handed_over(signed, rev)
            if pastes % 4 == 0:
                dictation_support.addendum_to(signed, timezone.now())
        if index % 21 == 20:
            models.Encounter.objects.filter(pk=enc.pk).update(destroyed_at=timezone.now(), state='destroyed')


def node_rows(rows, queries):
    node = shutil.which('node')
    done = subprocess.run([node, str(ROW_TEXT)], input=json.dumps({'rows': rows, 'queries': queries}),
                          capture_output=True, text=True, timeout=300, check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def node_lowered() -> dict:
    """{code point: [code points]} for every code point node's JavaScript lower-cases (tests/frontend/lower_table.cjs):
    a stand-in for the page's browser, with node's own tables (its ICU, which the test host or CI's runner sets), never
    a member's browser's, which may be newer (browser_lowered, CHROMIUM_153_NEWER)."""
    done = subprocess.run([shutil.which('node'), str(LOWER_TABLE)], capture_output=True, text=True, timeout=300,
                          check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    return {int(point): pieces for point, pieces in json.loads(done.stdout)['lowered'].items()}


def browser_lowered() -> tuple:
    """({engine: {code point: [code points]}}, {engine: why it is absent}) for the Chromium builds present on the test
    host - the walk's own and the newest installed in Playwright's browser folder (tests/frontend/lower_table.cjs
    --browsers, each on a blank page with every request refused): the tables the page's own rule reads in them."""
    done = subprocess.run([shutil.which('node'), str(LOWER_TABLE), '--browsers'], capture_output=True, text=True,
                          timeout=600, check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    found = json.loads(done.stdout)
    return ({engine['name']: {int(point): pieces for point, pieces in engine['lowered'].items()}
             for engine in found['engines']}, {engine['name']: engine['why'] for engine in found['absent']})


# The 28 letters Chromium 153.0.8010.12 (ICU 78, Unicode 17.0) lower-cases that node 22.22.0 and Chromium 147 (ICU 77.1,
# Unicode 16.0) do not - U+A7CE, U+A7D2, U+A7D4 and Beria Erfe's U+16EA0-U+16EB8 - each to the small letter it gives:
# measured over every code point in lane S's refutation round 2 (search[0]) and again for this table. Committed, so
# SearchLetterTests holds the server to them where no such browser is installed, CI among them (D-R2-42).
CHROMIUM_153_NEWER = {
    '\ua7ce': '\ua7cf', '\ua7d2': '\ua7d3', '\ua7d4': '\ua7d5',
    '\U00016ea0': '\U00016ebb', '\U00016ea1': '\U00016ebc', '\U00016ea2': '\U00016ebd', '\U00016ea3': '\U00016ebe',
    '\U00016ea4': '\U00016ebf', '\U00016ea5': '\U00016ec0', '\U00016ea6': '\U00016ec1', '\U00016ea7': '\U00016ec2',
    '\U00016ea8': '\U00016ec3', '\U00016ea9': '\U00016ec4', '\U00016eaa': '\U00016ec5', '\U00016eab': '\U00016ec6',
    '\U00016eac': '\U00016ec7', '\U00016ead': '\U00016ec8', '\U00016eae': '\U00016ec9', '\U00016eaf': '\U00016eca',
    '\U00016eb0': '\U00016ecb', '\U00016eb1': '\U00016ecc', '\U00016eb2': '\U00016ecd', '\U00016eb3': '\U00016ece',
    '\U00016eb4': '\U00016ecf', '\U00016eb5': '\U00016ed0', '\U00016eb6': '\U00016ed1', '\U00016eb7': '\U00016ed2',
    '\U00016eb8': '\U00016ed3',
}


def database_lowered() -> dict:
    """{code point: [code points]} for every code point the search's lower() changes (PostgreSQL's pg_c_utf8)."""
    with connection.cursor() as cursor:
        cursor.execute('SELECT point, low FROM (SELECT point, lower(chr(point) COLLATE "pg_c_utf8") AS low '
                       'FROM generate_series(1, 1114111) AS point WHERE point NOT BETWEEN 55296 AND 57343) AS letters '
                       'WHERE low <> chr(point)')
        return {point: [ord(piece) for piece in low] for point, low in cursor.fetchall()}


def sql_row_texts(ws) -> dict:
    """{id: the row's text as the search reads it} for every live document of ``ws`` (customer.search_row_text_sql)."""
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT e.id, {customer.search_row_text_sql()} FROM {customer.search_from_sql()} '
                       'WHERE e.workspace_id = %(workspace)s AND e.destroyed_at IS NULL',
                       {'workspace': ws.pk, 'space': customer.JS_WHITE_SPACE})
        return {str(pk): text for pk, text in cursor.fetchall()}


def searched(membership, words) -> list:
    """Every page of a search for ``words``, joined: the ids found, newest first."""
    out, before = [], None
    while True:
        page = customer.search_page(membership, words, before)
        assert page['total'] is None
        out += [row['id'] for row in page['encounters']]
        before = page['next']
        if before is None:
            return out


class SearchCase(ListCase):
    def search(self, text, before=None, client=None, status=200, **extra):
        body = {'text': text, 'before': before, **extra}
        answer = (client or self.member).post(SEARCH, data=json.dumps(body), content_type='application/json')
        self.assertEqual(answer.status_code, status, answer.content[:300])
        self.assertEqual(answer['Cache-Control'], 'no-store')
        return answer.json()

    def assert_a_search_leaves_only_ids_counts_and_fixed_words(self, before, after, session_before, found, refused,
                                                                logged, printed, marked, now):
        """The closed-world half of the no-leak test (integrated refutation round 2, I2-3): every row of every table, the
        member's session, the two answers' headers and cookies, every log record and everything printed, compared as a
        whole with what a served search (found) and a refused one (refused, over the member's limit) may leave."""
        from tests.test_read_audit import REQUEST_ID
        self.maxDiff = None
        member, practice = self.reviewer.pk, self.ws.pk
        sign_in = uuid.UUID(str(session_before[request_meta.SESSION_SIGN_IN_REF]))
        changed = rows_changed(before, after)
        # the served search's one read record, the refused one's one event, and the member's list.member window: nothing
        # else in any table, no row changed or removed anywhere (the session's own row included)
        record, = changed.pop('studio_accessrecord', {}).get('added') or [None]
        self.assertIsNotNone(record, changed)
        self.assertRegex(str(record.pop('id')), UUID_SHAPE)
        self.assertEqual(record, {
            'created_at': now, 'host': request_meta.CPT, 'view': read_audit.MEMBER_LIST, 'actor_id': member,
            'actor_kind': 'human', 'actor_role': models.Membership.REVIEWER, 'workspace_id': practice,
            'encounter_ids': [str(marked.pk)], 'export_id': None, 'count': 1, 'as_of': now,
            'filters': {'list': 'search', 'before': None}, 'reason': '', 'outcome': Record.SERVED, 'client': '127.0.0.1',
            'sign_in_ref': sign_in, 'request_id': REQUEST_ID})
        event, = changed.pop('studio_securityevent', {}).get('added') or [None]
        self.assertIsNotNone(event, changed)
        self.assertRegex(str(event.pop('id')), UUID_SHAPE)
        self.assertEqual(event, {
            'created_at': now, 'event': 'list.rate_limited', 'actor_id': member, 'actor_label': '', 'subject_id': member,
            'workspace_id': practice, 'data': {'scope': 'list.member', 'limit': 1, 'window_seconds': 60},
            'client': '127.0.0.1', 'sign_in_ref': sign_in, 'request_id': REQUEST_ID})
        windows = changed.pop('studio_ratewindow', {})
        self.assertEqual([{column: value for column, value in row.items() if column != 'id'} for row in windows.get('added', [])],
                         [{'scope': 'list.member', 'key': str(member), 'window_start': rate.window_start(60), 'count': 2,
                           'last_at': now}], windows)
        self.assertEqual((windows.get('removed'), windows.get('changed')), ([], []))
        self.assertEqual(changed, {}, 'nothing else, anywhere')
        # the session: what it was, nothing added or changed
        self.assertEqual(dict(self.member.session.items()), session_before)
        # the answers: exactly these headers, each with its fixed value or an id; no cookie
        for answer, extra in ((found, {}), (refused, {'Retry-After': str(answer_retry(refused))})):
            self.assertEqual(dict(answer.items()), {**search_answer_headers(answer, sign_in), **extra}, answer.status_code)
            self.assertEqual(list(answer.cookies), [], answer.status_code)
        # the log: the refused answer's one line, the method and the path only; nothing printed
        self.assertEqual([(name, level, msg, args, exc) for name, level, msg, args, exc in logged],
                         [('django.request', 'WARNING', '%s: %s', ('Too Many Requests', SEARCH), None)])
        self.assertEqual(printed, '')


class SearchPropertyTests(SearchCase):
    """The server's row text is the page's own (app.js documentRow, run by node over the rows the API served), and for
    random pieces of those texts the server finds what the page's rule finds - or more, only on rows or words holding a
    sigma or a dotted I - and never fewer."""

    def setUp(self):
        super().setUp()
        if shutil.which('node') is None:
            self.skipTest('node is not here: the page cannot be run')

    def test_the_server_reads_the_pages_text_and_finds_what_its_rule_finds(self):
        awkward_practice(self.ws, self.reviewer, 300)
        rows, _pages = self.walk()
        self.assertEqual(len(rows), 300)
        self.assertGreater(sum('addendum_signed' in row for row in rows), 10)  # said on the row, never in its text
        chance = random.Random(1450)
        page_texts = node_rows(rows, [])['texts']
        for kind, words in (('dictated', 'Dictated note'), ('paste', 'Pasted text'), ('upload', 'Uploaded file')):
            of_kind = [text for row, text in zip(rows, page_texts) if row['kind'] == kind]
            self.assertGreater(len(of_kind), 20, kind)
            self.assertTrue(all(words in text for text in of_kind), kind)
        queries = {'dictated', 'Dictated Note', 'notemedicare', 'pasted text'}
        for text in page_texts:
            for _ in range(2):
                start = chance.randrange(len(text))
                piece = text[start:min(len(text), start + chance.randint(1, 14))]
                queries.add(chance.choice([piece, piece.upper(), piece.lower(), piece.title(), f' {piece} ']))
        queries |= {'c', 'polyp', 'polypu', 'copyuploaded', 'medicareready', 'reviewnot entered', '6 nov 2026',
                    'nov 2026', '29 feb 2024', '29 feb 2026', '30 feb 2026', '1 jan 100', '10 oct 1000', 'i̇', 'istanbul',
                    'İSTANBUL', 'ασ', 'ας', 'ΑΣΚΛΗΠΙΟΣ', 'σ', 'ς', 'Σ', 'zzz', '%', '_', '\\', "'", '<b>', '&amp;', '·',
                    ' · ', 'ss', 'ß', 'k', 'ﬁ', 'fi', 'ＦＵＬＬ', 'full', '🙂', 'x' * 161, 'ω', 'ŉ', 'ʼn', 'ⅷ', 'ⓐ', 'ǆ',
                    'untitled document', 'earlier review', 'not entered', "drop table", '᠎', 'mongolian',
                    '`tick`', '"quoted"', 'ideographic'}
        queries = sorted(query for query in queries if customer.search_words(query))
        page = node_rows(rows, queries)
        self.assertEqual(page['texts'], page_texts)
        server = sql_row_texts(self.ws)
        computed = {row['id'] for row in rows if row['state'] not in customer.state.LABELS and row['state'] != 'earlier'}
        self.assertFalse(computed)  # every stored state is one of today's: the text is the page's exactly
        self.assertEqual({row['id']: server[row['id']] for row in rows},
                         {row['id']: text for row, text in zip(rows, page_texts)})
        membership = membership_of(self.reviewer)
        order = [row['id'] for row in rows]
        texts = dict(zip(order, page_texts))
        exact = more = 0
        for query, wanted in zip(queries, page['found']):
            words = customer.search_words(query)
            if customer.search_length(words) > customer.SEARCH_MAX_CHARS:
                continue
            with self.subTest(query=query):
                found = searched(membership, words)
                self.assertEqual(found, [item for item in order if item in set(found)])  # newest first, each once
                self.assertLessEqual(set(wanted), set(found))  # never fewer than the page's rule
                extra = set(found) - set(wanted)
                for item in extra:  # more only where a letter lower-cases by its neighbours or into two
                    self.assertTrue(any(ch in texts[item] + words for ch in customer.SEARCH_FOLDED), (query, texts[item]))
                exact, more = exact + (not extra), more + bool(extra)
        self.assertGreater(exact, 400)
        self.assertGreater(more, 0)  # the superset was met, so the rule above was tested


class SearchLetterTests(SearchCase):
    """The page lower-cases with its browser's tables, the search with PostgreSQL 17's pg_c_utf8 (Unicode 15.1). Read
    over every code point in each engine present - node (a stand-in; here 22.22.0, Unicode 16.0), the walk's Chromium
    (here 147, Unicode 16.0) and the newest Chromium installed (here 153, Unicode 17.0), one that is absent skipped by
    name - and against a committed table of Chromium 153's newer letters (CHROMIUM_153_NEWER, held where no browser is
    installed), each differs from the database only where the search folds: every letter it alone lower-cases is in
    customer.SEARCH_NEWER, to the same small letter, and U+0130 is the one letter both lower-case, differently. An
    engine on a later Unicode release, an ICU upgrade or a PostgreSQL upgrade fails here and names its letters. These
    are the test host's engines, never a member's browser: one on a Unicode release newer than all of them can
    lower-case a letter the search does not fold, until SEARCH_NEWER is extended (D-R2-42; API.md's known limits). And
    each pair of SEARCH_NEWER - its partners the browsers' own, never Python's (Unicode 15.0) - is found in either case
    by either letter."""

    def setUp(self):
        super().setUp()
        if shutil.which('node') is None:
            self.skipTest('node is not here: the page cannot be run')

    def test_the_browser_and_the_database_lower_case_alike_except_where_the_search_folds(self):
        database = database_lowered()
        browsers, absent = browser_lowered()
        for engine, page in {'node': node_lowered(), **browsers}.items():
            with self.subTest(engine=engine):
                only_page = {chr(point): ''.join(map(chr, page[point])) for point in set(page) - set(database)}
                # each letter only this engine lower-cases is folded, to the letter it gives; an older engine
                # lower-cases fewer, and its page finds fewer than the search, which "never fewer" allows
                self.assertLessEqual(only_page.items(), customer.SEARCH_NEWER.items(), sorted(
                    f'U+{ord(letter):04X}' for letter, small in only_page.items()
                    if customer.SEARCH_NEWER.get(letter) != small))
                self.assertEqual(set(database) - set(page), set())  # nothing the database alone lower-cases
                self.assertEqual({point for point in set(page) & set(database) if page[point] != database[point]},
                                 {0x130})
                self.assertEqual((page[0x130], database[0x130]), ([0x69, 0x307], [0x69]))  # i and the dot above, or i
                # the dot above is the one character a lower case adds, so customer.search_length is the same before
                # and after
                self.assertEqual({point for point, pieces in page.items() if len(pieces) != 1}, {0x130})
        for engine, why in absent.items():  # an engine not installed on this host is skipped, by name
            with self.subTest(engine=engine):
                self.skipTest(why)
        # Chromium 153's newer letters, committed: held where no such browser is installed (CI among them)
        self.assertLessEqual(CHROMIUM_153_NEWER.items(), customer.SEARCH_NEWER.items(), sorted(
            f'U+{ord(letter):04X}' for letter, small in CHROMIUM_153_NEWER.items()
            if customer.SEARCH_NEWER.get(letter) != small))
        # the fold of words holding all of them: each letter of FROM to the letter at its place in TO, and the dot last,
        # past TO's end (dropped)
        fold_from, fold_to = customer.search_fold(''.join(customer.SEARCH_NEWER))
        self.assertEqual(dict(zip(fold_from, fold_to)), {'\u03c2': '\u03c3', **customer.SEARCH_NEWER})
        self.assertEqual((len(fold_from) - len(fold_to), fold_from[-1]), (1, '\u0307'))

    def test_each_letter_only_the_browser_lower_cases_is_found_in_either_case(self):
        pairs = sorted(customer.SEARCH_NEWER.items())  # each newer capital and its small letter, the browsers' (above)
        titles = {}
        for capital, small in pairs:  # one title in each case
            titles[capital] = {str(f.encounter(self.ws, self.reviewer, title=f'Synthetic {letter} letter note').pk)
                               for letter in (capital, small)}
        rows, _pages = self.walk()
        queries = [(letter, capital) for capital, small in pairs for letter in (capital, small)]
        membership = membership_of(self.reviewer)
        for (query, capital), node_found in zip(queries, node_rows(rows, [query for query, _ in queries])['found']):
            with self.subTest(letter=f'U+{ord(query):04X}'):
                found = set(searched(membership, query))
                # the letter's title in either case: what the page's rule finds in a browser that lower-cases it
                self.assertEqual(found, titles[capital])
                self.assertLessEqual(set(node_found), found)  # and never fewer than node's rule finds


class SearchTests(SearchCase):
    def test_the_answer_is_the_lists_shape_newest_first_with_no_total(self):
        made = mixed_practice(self.ws, self.reviewer, 30)
        answer = self.search('list note')
        self.assertEqual(set(answer), {'encounters', 'next', 'total', 'workspace'})
        self.assertEqual(answer['workspace'], str(self.ws.pk))
        self.assertEqual((answer['next'], answer['total']), (None, None))
        joined, _pages = self.walk()
        self.assertEqual(answer['encounters'], joined)  # every row holds the words: the whole list, rows identical
        self.assertEqual(len(answer['encounters']), len(made))

    def test_results_page_by_50_from_the_cursor_each_once(self):
        mixed_practice(self.ws, self.reviewer, 120)
        mixed_practice(self.ws, self.reviewer, 10, title='Synthetic other words')
        pages, before = [], None
        while True:
            page = self.search('list note', before)
            pages.append(page)
            before = page['next']
            if before is None:
                break
        self.assertEqual([len(page['encounters']) for page in pages], [50, 50, 20])
        ids = [row['id'] for page in pages for row in page['encounters']]
        self.assertEqual(len(ids), len(set(ids)))
        listed, _ = self.walk()
        self.assertEqual(ids, [row['id'] for row in listed if 'list note' in row['title'].lower()])
        self.assertTrue(all(page['total'] is None for page in pages))

    def test_a_tie_of_six_across_the_page_edge_keeps_the_id_order_whatever_the_plan(self):
        # the search pages in the list's order - created_at, then id: with the index and without it (a sequential scan
        # and a sort, where rows of one created_at come in no order of their own) the pages are the same, each row once
        made = mixed_practice(self.ws, self.reviewer, 47)
        moment = timezone.now() - timedelta(days=1)
        for offset, enc in enumerate(reversed(made)):
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=moment + timedelta(seconds=offset + 1))
        tied = [models.Encounter.objects.create(id=uuid.UUID(int=index + 1), workspace=self.ws, created_by=self.reviewer,
                                                title=f'Synthetic list note tied {index}') for index in range(6)]
        models.Encounter.objects.filter(pk__in=[enc.pk for enc in tied]).update(created_at=moment)  # rows 48 to 53
        expected = [str(enc.pk) for enc in made] + [str(enc.pk) for enc in reversed(tied)]
        for plan in ('the index', 'a sort'):
            with self.subTest(plan=plan):
                with connection.cursor() as cursor:
                    for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                        cursor.execute(f'SET {name} = {"on" if plan == "the index" else "off"}')
                try:
                    pages, before = [], None
                    while True:
                        pages.append(self.search('list note', before))
                        before = pages[-1]['next']
                        if before is None or len(pages) > 5:
                            break
                finally:
                    with connection.cursor() as cursor:
                        for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                            cursor.execute(f'RESET {name}')
                self.assertEqual([row['id'] for page in pages for row in page['encounters']], expected)
                self.assertEqual([len(page['encounters']) for page in pages], [50, 3])

    def test_another_practice_and_tombstones_are_never_found(self):
        mine = f.encounter(self.ws, self.reviewer, title='Synthetic polypectomy note')
        f.encounter(self.other_ws, self.outsider, title='Synthetic polypectomy note of another practice')
        gone = f.encounter(self.ws, self.reviewer, title='Synthetic polypectomy note destroyed')
        models.Encounter.objects.filter(pk=gone.pk).update(destroyed_at=timezone.now())  # its title kept, for the test
        self.assertEqual([row['id'] for row in self.search('polypectomy')['encounters']], [str(mine.pk)])
        their_cursor = paging.cursor_of(timezone.now() + timedelta(days=1), uuid.uuid4())
        self.assertEqual([row['id'] for row in self.search('polypectomy', their_cursor)['encounters']], [str(mine.pk)])

    def test_words_made_of_sql_match_only_themselves(self):
        plain = f.encounter(self.ws, self.reviewer, title='Synthetic plain note')
        marked = f.encounter(self.ws, self.reviewer, title="Synthetic 50% _x_ a\\b O'Neil note")
        for words, expected in (('%', [marked]), ('_', [marked]), ('\\', [marked]), ("'", [marked]),
                                ("O'Neil", [marked]), ('%x%', []), ('_x_', [marked]), ("' OR '1'='1", []),
                                ('note', [marked, plain]), ('*', []), ('.', [])):
            with self.subTest(words=words):
                self.assertEqual([row['id'] for row in self.search(words)['encounters']],
                                 [str(enc.pk) for enc in expected])

    def test_blank_or_non_text_words_answer_400_and_record_nothing(self):
        f.encounter(self.ws, self.reviewer, title='Synthetic note')
        required = {'error': 'Type the words to search for.', 'details': {}}
        before = (Record.objects.count(), models.RateWindow.objects.count())
        for text in ('', '   ', '　 ﻿', None, 5, ['note'], {'text': 'note'}, True):
            with self.subTest(text=text):
                self.assertEqual(self.search(text, status=400), required)
        answer = self.member.post(SEARCH, data=json.dumps({'before': None}), content_type='application/json')
        self.assertEqual((answer.status_code, answer.json()), (400, required))
        for body, content_type in (('note', 'text/plain'), ('[1, 2]', 'application/json'), ('{', 'application/json')):
            with self.subTest(body=body):
                self.assertEqual(self.member.post(SEARCH, data=body, content_type=content_type).status_code, 400)
        unreadable = {'error': 'That part of the list could not be read. Open the list again.', 'details': {}}
        for cursor in ('yesterday', 5, '', ['20261126T101500.123456Z~0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17']):
            with self.subTest(cursor=cursor):
                self.assertEqual(self.search('note', cursor, status=400), unreadable)
        self.assertEqual((Record.objects.count(), models.RateWindow.objects.count()), before)

    def test_too_long_or_unstorable_words_are_an_empty_page_recorded_with_count_0(self):
        self.enterContext(mock.patch.object(timezone, 'now', return_value=timezone.now()))  # one UTC day for the repeats
        f.encounter(self.ws, self.reviewer, title='Synthetic note')
        for words in ('n' * 241, 'note\x00', 'note\ud800', '\ud800'):
            with self.subTest(words=repr(words)), mock.patch.object(customer, 'search_page') as asked:
                self.assertEqual(self.search(words), {'encounters': [], 'next': None, 'total': None,
                                                       'workspace': str(self.ws.pk)})
                asked.assert_not_called()
        with mock.patch.object(customer, 'search_page', wraps=customer.search_page) as asked:
            self.assertEqual(self.search('n' * 240)['encounters'], [])  # at the bound: searched
        asked.assert_called_once()
        # each an empty page recorded with count 0 - the same page each time, so one row and its repeats
        (row,) = Record.objects.filter(view=read_audit.MEMBER_LIST)
        self.assertEqual((row.count, row.encounter_ids, row.filters), (0, [], {'list': 'search', 'before': None}))
        self.assertEqual(models.AccessRecordRepeat.objects.get(record_id=row.pk).repeats, 4)

    def test_the_fold_reads_only_the_newer_letters_the_words_hold(self):
        # translate reads FROM for every character of every row, so a search folds only the newer letters its words hold,
        # in either case: one they do not hold cannot take part in a match (SearchLetterTests finds each in either case)
        self.assertEqual(customer.search_fold('\u03b1\u03c3'), ('\u03c2\u0307', '\u03c3'))
        self.assertEqual(customer.search_fold('i\u0307 note'), ('\u03c2\u0307', '\u03c3'))
        self.assertEqual(customer.search_fold('x\u1c89'), ('\u03c2\u1c89\u0307', '\u03c3\u1c8a'))  # a capital
        self.assertEqual(customer.search_fold('\u0264 \U00010d70'),  # small letters: their capitals are folded
                         ('\u03c2\ua7cb\U00010d50\u0307', '\u03c3\u0264\U00010d70'))

    def test_the_words_are_counted_without_the_combining_dot_above(self):
        # the page lower-cases a dotted capital I to two characters (i and U+0307; SearchLetterTests), so 121 of them
        # typed lower-case are 242 characters its rule matches: counted without the dot they are 121 - searched, found,
        # as when typed as capitals; more than 240 letters, dots or none, are still an empty page, unsearched
        dotted = f.encounter(self.ws, self.reviewer, title='\u0130' * 121)
        for words in ('i\u0307' * 121, '\u0130' * 121):
            with self.subTest(words=f'{len(words)} characters'):
                self.assertEqual([row['id'] for row in self.search(words)['encounters']], [str(dotted.pk)])
        for words, length, read in (('n' * 241, 241, False), ('n' * 241 + '\u0307', 241, False),
                                    ('n' * 240 + '\u0307' * 3, 240, True)):
            with self.subTest(words=f'{len(words)} characters'):
                self.assertEqual(customer.search_length(words), length)
                with mock.patch.object(customer, 'search_page', wraps=customer.search_page) as asked:
                    self.assertEqual(self.search(words), {'encounters': [], 'next': None, 'total': None,
                                                           'workspace': str(self.ws.pk)})
                self.assertEqual(asked.called, read)
        membership = membership_of(self.reviewer)  # search_page's own guard counts the same way
        self.assertEqual(searched(membership, 'i\u0307' * 121), [str(dotted.pk)])
        with self.assertRaises(ValueError):
            customer.search_page(membership, 'n' * 241 + '\u0307')

    def test_a_get_or_head_answers_405_and_the_search_needs_the_csrf_token(self):
        self.assertEqual(self.member.get(SEARCH).status_code, 405)
        self.assertEqual(self.member.head(SEARCH).status_code, 405)
        strict = member_client(self.reviewer, enforce_csrf_checks=True)
        refused = strict.post(SEARCH, data=json.dumps({'text': 'note'}), content_type='application/json')
        self.assertEqual(refused.status_code, 403)
        self.assertFalse(Record.objects.filter(view=read_audit.MEMBER_LIST).exists())

    def test_a_marker_searched_for_is_in_no_record_event_log_or_header(self):
        # every form of the words (search_marker_hits: as typed, case-folded, percent- and plus-decoded, base64 and
        # base64url) in every row of SEARCH_MARKER_TABLES, the session store decoded, the answers' headers and cookies,
        # every log record as the console handler formats it - its exception text included - and what was printed
        # (integrated refutation round 1, phileak-0 and phileak-2)
        now = self.enterContext(mock.patch.object(timezone, 'now', return_value=timezone.now()))()  # one window
        marked = f.encounter(self.ws, self.reviewer, title='Synthetic ZZ-SEARCH-MARKER note')
        seen, logged, printed = [], [], io.StringIO()
        formatter = logging.Formatter()

        class Keep(logging.Handler):
            def emit(self, record):
                seen.append(f'{formatter.format(record)} {record.args!r}')
                logged.append((record.name, record.levelname, record.msg, record.args, record.exc_info))
        keep = Keep(level=logging.DEBUG)
        root = logging.getLogger()
        root.addHandler(keep)
        previous = root.level
        root.setLevel(logging.DEBUG)
        self.assertEqual(self.member.get(LIST).status_code, 200)  # the client's handler built before anything is watched
        before = every_row()
        session_before = dict(self.member.session.items())
        try:
            with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
                found = self.member.post(SEARCH, data=json.dumps({'text': 'zz-search-marker', 'before': None}),
                                         content_type='application/json')
                with self.settings(LIST_PAGES_LIMIT_PER_MEMBER=(1, 60)):  # and a refused one
                    refused = self.member.post(SEARCH, data=json.dumps({'text': 'zz-search-marker'}),
                                               content_type='application/json')
        finally:
            root.removeHandler(keep)
            root.setLevel(previous)
        self.assertEqual((found.status_code, refused.status_code), (200, 429))
        self.assertEqual(len(found.json()['encounters']), 1)
        # integrated refutation round 2, I2-3 (failclosed-1): CLOSED WORLD - what the two searches left anywhere is
        # compared as a whole with what they may leave (ids, counts, times and fixed words), so no form of the words,
        # derived however (hex, a digest, base32, ...), can hide in a row, a session, a header or a log record; the
        # form checks below are the second line
        self.assert_a_search_leaves_only_ids_counts_and_fixed_words(before, every_row(), session_before, found, refused,
                                                                   logged, printed.getvalue(), marked, now)
        stored = [json.dumps(list(table.objects.values()), default=str) for table in SEARCH_MARKER_TABLES]
        store = import_module(settings.SESSION_ENGINE).SessionStore()
        sessions = list(Session.objects.all())
        self.assertTrue(sessions)  # the member's own session is read, decoded
        for row in sessions:
            stored += [row.session_data, json.dumps(store.decode(row.session_data), default=str)]
        for answer in (found, refused):
            stored.append(json.dumps(dict(answer.items())))
            stored.append(json.dumps([morsel.OutputString() for morsel in answer.cookies.values()]))  # Set-Cookie
        stored += [json.dumps(seen), printed.getvalue()]
        self.assertTrue(models.SecurityEvent.objects.filter(event='list.rate_limited').exists())
        self.assertEqual(search_marker_hits(stored, ('zz-search-marker', 'search-marker')), [])
        # the control: each form, written where a guard reads, is found
        for form in sorted(search_marker_forms('zz-search-marker')):
            with self.subTest(form=form):
                self.assertTrue(search_marker_hits([json.dumps({'reason': form})], ('zz-search-marker',)))
                self.assertTrue(search_marker_hits([urllib.parse.quote_plus(form)], ('zz-search-marker',)))

    def test_searches_count_toward_the_members_limit_and_a_first_page_does_not(self):
        f.encounter(self.ws, self.reviewer, title='Synthetic note')
        moment = timezone.now()
        with self.settings(LIST_PAGES_LIMIT_PER_MEMBER=(2, 60)), mock.patch.object(timezone, 'now', return_value=moment):
            self.search('note')
            self.search('note')
            with mock.patch.object(customer, 'search_page', wraps=customer.search_page) as built:
                answer = self.member.post(SEARCH, data=json.dumps({'text': 'note'}), content_type='application/json')
            listed = self.member.get(LIST)
        built.assert_not_called()  # refused unread: the refused search never ran
        self.assertEqual((answer.status_code, answer.json()['error'], listed.status_code), (429, 'rate_limited', 200))
        self.assertEqual(models.SecurityEvent.objects.filter(event='list.rate_limited').count(), 1)


class PracticeNamedTests(SearchCase):
    """Integrated refutation round 1, exact-0 (I1-2): a member active in two practices - the oldest active membership
    is the one read, on every request - whose access to it is turned off between a list's pages, or a search's. Every
    page and search answer names the practice it was read in, as its member.list record does, so the page can tell
    another practice's page from its own list's (the page then draws none of it: app.js, I1-2)."""

    def setUp(self):
        super().setUp()
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        self.ids = {'A': set(), 'B': set()}
        for _ in range(60):  # interleaved by created_at, so A's cursor has B's older rows to page to
            for name, ws, title in (('A', self.ws, 'Synthetic list note'), ('B', self.other_ws, 'Synthetic B list note')):
                self.ids[name] |= {str(enc.pk) for enc in mixed_practice(ws, self.reviewer, 1, title=title)}
        self.names = {'A': str(self.ws.pk), 'B': str(self.other_ws.pk)}

    def access_to_a(self, active):
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(active=active)

    def read_in(self, answer, practice, *, rows_given=True):
        """The answer names ``practice``, its rows are that practice's, and its record names both."""
        record = models.AccessRecord.objects.filter(view=read_audit.MEMBER_LIST).latest('created_at')
        rows = {row['id'] for row in answer['encounters']}
        self.assertEqual(answer['workspace'], self.names[practice])
        self.assertTrue((rows or not rows_given) and rows <= self.ids[practice], practice)
        self.assertEqual((str(record.workspace_id), set(record.encounter_ids)), (self.names[practice], rows))

    def test_each_page_and_search_names_the_practice_it_was_read_in_across_an_access_change(self):
        first = self.page('documents')
        self.read_in(first, 'A')
        self.access_to_a(False)  # A's owner turns the member's access to A off: B is read now, with A's cursor
        self.read_in(self.page('documents', before=first['next']), 'B')
        self.read_in(self.search('list note'), 'B')  # a first search, too
        self.access_to_a(True)  # and back: the oldest active membership, A, is read again
        found = self.search('list note')
        self.read_in(found, 'A')
        self.access_to_a(False)
        self.read_in(self.search('list note', before=found['next']), 'B')
        self.read_in(self.page('queue'), 'B', rows_given=False)
        recent = self.page('recent')
        self.assertEqual(recent['workspace'], self.names['B'])


@override_settings(STORAGES=PLAIN_STATIC)
class SearchStatementTests(ListStatementTests):
    """C1: a search is at most 14 statements per request, a first page and a later one, the same at 51 and 5,000
    documents; its builder's own (customer.search_page) at most 4."""

    def test_each_page_is_the_same_number_of_statements_at_51_and_5000_documents(self):  # the lists' own, not run here
        pass

    def test_a_whole_list_on_its_first_page_pays_no_count(self):  # likewise
        pass

    def searches(self, client, before=None):
        with CaptureQueriesContext(connection) as seen:
            answer = client.post(SEARCH, data=json.dumps({'text': 'Synthetic bulk', 'before': before}),
                                 content_type='application/json')
        self.assertEqual(answer.status_code, 200)
        return len(seen.captured_queries), answer.json()

    def test_a_search_is_the_same_number_of_statements_at_51_and_5000_documents(self):
        counted = {}
        for name, user in (('small', self.small_user), ('large', self.large_user)):
            client = member_client(user)
            first, page = self.searches(client)
            later, _ = self.searches(client, page['next'])
            membership = membership_of(user)
            with CaptureQueriesContext(connection) as own:
                customer.search_page(membership, 'Synthetic bulk', page['next'])
            counted[name] = {'first': first, 'later': later, 'builder': len(own.captured_queries)}
        self.assertEqual(counted['small'], counted['large'])
        self.assertLessEqual(counted['large']['first'], 14)
        self.assertLessEqual(counted['large']['later'], 14)
        self.assertEqual(counted['large']['builder'], 3)  # the search, then the page's rounds and files


class SearchPlanTests(ListPlanTests):
    def test_every_statement_of_a_list_page_reads_an_index(self):  # ListPlanTests' own, not run again here
        pass

    def test_the_sessions_two_counts_read_an_index(self):  # likewise
        pass

    def test_the_search_reads_studio_enc_ws_time_and_scans_no_table(self):
        membership = membership_of(self.user)
        for words in ('zzz-no-such-words', 'Synthetic bulk note 1', 'σ'):
            with self.subTest(words=words):
                with CaptureQueriesContext(connection) as seen:
                    customer.search_page(membership, words)
                sql = seen.captured_queries[0]['sql']
                self.assertIn('strpos(', sql)
                with connection.cursor() as cursor:
                    cursor.execute('EXPLAIN ' + sql)
                    plan = '\n'.join(row[0] for row in cursor.fetchall())
                shape = '\n'.join(line for line in plan.splitlines() if 'Filter:' not in line)[:2000]  # the nodes only
                self.assertIn('studio_enc_ws_time', plan, shape)
                for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'studio_sourcerevision'):
                    self.assertNotIn(f'Seq Scan on {table}', plan, shape)


# Section 8's bench shape (lane M's ops/bench/benchdata.py STATE_MIX, "a live-like mix of today's derived states"): of
# 1,000 documents, 30 ready, 15 needs_review and 5 awaiting_answer - about one in twenty waits - 30 failed, 20 no_codes
# and 900 reviewed; each document has its finished round.
LIVE_STATE_MIX = (['ready'] * 30 + ['needs_review'] * 15 + ['awaiting_answer'] * 5 + ['failed'] * 30 + ['no_codes'] * 20
                  + ['reviewed'] * 900)


def live_like_practice(ws, by, count, *, seed):
    """``count`` documents of ``ws`` shaped like live's and like section 8's bench: each with its revision and its
    finished coding round, a state of LIVE_STATE_MIX, a quarter with a PDF first file, each its own created_at (the
    first newest) - made in bulk, for the plans at a practice that is most of the table."""
    chance = random.Random(seed)
    now = timezone.now()
    insurance = ('medicare', 'medicaid', 'commercial', 'unknown')
    encounters = models.Encounter.objects.bulk_create(
        [models.Encounter(workspace=ws, title=f'Synthetic GI note {n:05d} colonoscopy with biopsy', created_by=by,
                          state=chance.choice(LIVE_STATE_MIX),
                          user_values={'service_date': '2026-11-02', 'insurance': chance.choice(insurance)})
         for n in range(count)], batch_size=2000)
    revisions = Revision.objects.bulk_create(
        [Revision(encounter=enc, number=1, kind=Revision.UPLOAD if n % 4 == 0 else Revision.PASTE,
                  synthetic_attested_by=by, synthetic_attested_at=now, created_by=by)
         for n, enc in enumerate(encounters)], batch_size=2000)
    Round.objects.bulk_create([Round(encounter=enc, revision=rev, number=1, trigger=Round.UPLOAD, context={},
                                     state=Round.DONE) for enc, rev in zip(encounters, revisions)], batch_size=2000)
    SourceFile.objects.bulk_create([SourceFile(encounter=enc, original_name='synthetic.pdf', media_type=PDF, size=4448,
                                               sha256='0' * 64, storage_name=f'{ws.pk}/live-{uuid.uuid4()}',
                                               uploaded_by=by)
                                    for n, enc in enumerate(encounters) if n % 4 == 0], batch_size=2000)
    table, revision_table = models.Encounter._meta.db_table, Revision._meta.db_table
    with connection.cursor() as cursor:  # its current revision, and its own created_at: one statement each
        cursor.execute(f'UPDATE {table} e SET current_revision_id = r.id FROM {revision_table} r '
                       'WHERE r.encounter_id = e.id AND e.workspace_id = %s', [ws.pk])
        cursor.execute(f"UPDATE {table} e SET created_at = %s - n.k * interval '1 second' FROM (SELECT id, "
                       f'row_number() OVER (ORDER BY title) AS k FROM {table} WHERE workspace_id = %s) n '
                       'WHERE n.id = e.id', [now, ws.pk])


class PlanAtEighteenThousandTests(TransactionTestCase):
    """D-R2-37 (RELEASE-2-SPEC R2-19's tests, R2-23's acceptance, section 8's plans): at one practice of 18,000 documents
    among 20,000 - most of the table - shaped like live's (live_like_practice) and committed, so VACUUM can run: after
    ANALYZE alone (the state right after a seed) and again after VACUUM ANALYZE, every statement that reads a page - its
    rows, round flags and first files, the documents' and the queue's, first and later - and the search reads by an index:
    no Seq Scan on studio_encounter, studio_codinground or studio_sourcefile (nor the revisions, for the search). An
    exact COUNT of a whole list - the two first pages' totals and session_json's two counts - cannot avoid reading the
    practice when it is most of the table, so it is held to its time instead: at most 20 ms, the best of twenty
    (planning and execution, as EXPLAIN ANALYZE reports them), and it reads no whole rounds or files table either. The
    first state is ANALYZE's alone, controlled and checked: autovacuum is off on the four tables for the test (an
    autovacuum of the rounds inside the build let the EXISTS mutant R1-13 pass here; lane S refutation round 2,
    plans[1]), and no page of the rounds is marked all-visible until the second state's VACUUM, which marks them."""

    COUNT_MS = 20
    # release 4 (lane SV; CONTRACT J7): the session's counts by state read every document of the practice and probe its
    # rounds once each, by the rounds' encounter index alone (customer.state_counts) - 57 ms after ANALYZE, where each
    # probe also reads the table's own page and PostgreSQL compiles the statement, 33 ms after VACUUM ANALYZE (least of
    # forty, 2026-12-27, this host). The first is held to 100: with every processor of the host at work its least of
    # twenty was 70.8 ms (2026-12-26). The second is held to about twice its time, and so a plan that probes each
    # document twice, 76 ms there, is caught
    STATES_MS = {'after ANALYZE': 100, 'after VACUUM ANALYZE': 70}
    # release 4 (lane SV; CONTRACT J7): the new pages' rows at this practice (best of five, 2026-11-30, this host):
    # the finished list and the state filter walk the practice's index probing each document - at most 48 ms here, where
    # nothing matches, and 71 for a list that probes each one twice (2026-12-27) -; a sort by title, state or date reads
    # the whole practice and sorts it - at most 41.3, 96.3 and 59.1 ms, a later page by state probing each document
    # twice, held to about twice that
    WALKED_MS, TITLE_MS, STATE_SORT_MS, DATE_MS = 70, 90, 200, 120

    def autovacuum_back(self, tables):
        with connection.cursor() as cursor:
            for table in tables:
                cursor.execute(f'ALTER TABLE {table} RESET (autovacuum_enabled)')

    def rounds_all_visible(self) -> int:
        """The rounds table's pages the visibility map marks all-visible, as the planner reads them (relallvisible, set
        by ANALYZE and VACUUM: 0 until a VACUUM has marked a page)."""
        with connection.cursor() as cursor:
            cursor.execute('SELECT relallvisible FROM pg_class WHERE oid = to_regclass(%s)', ['studio_codinground'])
            return cursor.fetchone()[0]

    def fresh_files(self, tables) -> list:
        """Release 4 (lane SV): ``tables`` start the test on files of their own, so no page is all-visible before the
        seed. They hold no row here, but the test cases before this one rolled back what they wrote (lane SV's
        NewListPlanTests, 20,000 documents, runs last of them), and an autovacuum of those dead rows that runs
        before autovacuum is turned off leaves the pages it empties all-visible; the seed fills some and not the
        rest (lane SV's run d1: 95 all-visible pages of the rounds after ANALYZE, an autovacuum of the four tables
        inside the run). A TRUNCATE of ``tables`` and of every table it cascades to - found from the catalog's
        foreign keys, each read first - gives them new files: it removes no row, and the test stops, naming the
        table, when one holds a row. Answers the tables it reached."""
        with connection.cursor() as cursor:
            cursor.execute('WITH RECURSIVE reached(oid) AS ('
                           'SELECT to_regclass(name)::oid FROM unnest(%s::text[]) AS name '
                           'UNION SELECT foreign_key.conrelid FROM pg_constraint AS foreign_key JOIN reached '
                           "ON foreign_key.confrelid = reached.oid WHERE foreign_key.contype = 'f') "
                           'SELECT oid::regclass::text FROM reached ORDER BY 1', [list(tables)])
            reached = [row[0] for row in cursor.fetchall()]
            self.assertTrue(set(tables) <= set(reached), reached)
            holding = []
            for table in reached:
                cursor.execute(f'SELECT EXISTS (SELECT 1 FROM {table})')
                if cursor.fetchone()[0]:
                    holding.append(table)
            self.assertEqual(holding, [], 'a table the TRUNCATE would empty holds rows')
            cursor.execute(f'TRUNCATE {", ".join(tables)} CASCADE')
        self.assertEqual(self.rounds_all_visible(), 0)
        return reached

    def explain(self, sql):
        """(the plan EXPLAIN ANALYZE reports for ``sql``, its planning and execution time in ms)."""
        with connection.cursor() as cursor:
            cursor.execute('EXPLAIN (ANALYZE, TIMING OFF) ' + sql)
            lines = [row[0] for row in cursor.fetchall()]
        took = [float(line.split(':')[1].split()[0]) for line in lines
                if line.startswith(('Planning Time:', 'Execution Time:'))]
        self.assertEqual(len(took), 2, lines[-3:])
        return '\n'.join(lines), sum(took)

    def fastest(self, sql, took, bound):
        """The least of ``took`` and at most nineteen readings more, none once one is within ``bound``: on a busy
        machine five can all have waited for a processor (72.8 ms of 70 at a load of 42, 2026-12-25). A slow plan is
        slow in each of them, and where the least of five is four times over ``bound`` there is no sixth."""
        for more in range(19):
            if took <= bound or more >= 4 and took > 4 * bound:
                break
            took = min(took, self.explain(sql)[1])
        return took

    def test_at_one_practice_of_18000_pages_and_searches_read_an_index_and_each_count_is_held_to_its_time(self):
        tables = ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'studio_sourcerevision')
        with connection.cursor() as cursor:  # 'after ANALYZE' is ANALYZE's alone: no autovacuum reaches the seed first
            for table in tables:
                cursor.execute(f'ALTER TABLE {table} SET (autovacuum_enabled = false)')
        self.addCleanup(self.autovacuum_back, tables)
        self.fresh_files(tables)  # release 4 (lane SV): nor an autovacuum of the rows test cases before it rolled back
        ws, others = f.workspace('Synthetic practice of 18,000'), f.workspace('Synthetic other practices')
        user = f.member(ws)
        live_like_practice(ws, user, 18000, seed=18000)
        live_like_practice(others, f.member(others), 2000, seed=2000)
        self.assertEqual(models.Encounter.objects.count(), 20000)
        membership = membership_of(user)
        waiting = models.Encounter.objects.filter(workspace=ws, state__in=customer.QUEUE_STATES).count()
        self.assertTrue(700 < waiting < 1100, waiting)  # about one in twenty, each with its round
        for state, command in (('after ANALYZE', 'ANALYZE'), ('after VACUUM ANALYZE', 'VACUUM ANALYZE')):
            with connection.cursor() as cursor:
                for table in tables:
                    cursor.execute(f'{command} {table}')
            if command == 'ANALYZE':  # the state checked, not assumed: no VACUUM has reached the rounds of the seed
                self.assertEqual(self.rounds_all_visible(), 0, state)
            else:  # and the reading sees a VACUUM when one has run
                self.assertGreater(self.rounds_all_visible(), 0, state)
            with CaptureQueriesContext(connection) as seen:
                documents = customer.list_page(membership, 'documents')
                customer.list_page(membership, 'documents', documents['next'])
                queue = customer.list_page(membership, 'queue')
                customer.list_page(membership, 'queue', queue['next'])
                counts = customer.session_json(user, membership)['counts']
                for words in ('zzz-no-such-words', 'note 01234 colonoscopy', '\u03c3'):
                    customer.search_page(membership, words)
            # release 4 (lane SV; CONTRACT J7): the counts add the documents by state - every one has its round here
            by_state = {**dict.fromkeys(customer.COUNT_STATES, 0),
                        **{name: models.Encounter.objects.filter(workspace=ws, state=name).count()
                           for name in customer.state.LABELS}}
            self.assertEqual((documents['total'], queue['total'], counts), (
                18000, waiting, {'documents': 18000, 'queue': waiting, 'states': by_state}))
            statements = [item['sql'] for item in seen.captured_queries]
            self.assertEqual(sum(sql.startswith('SELECT COUNT(*)') for sql in statements), 4)
            self.assertEqual(sum(is_states_count(sql) for sql in statements), 1)
            self.assertEqual(sum('strpos(' in sql for sql in statements), 3)
            for sql in statements:
                plan, took = self.explain(sql)
                with self.subTest(state=state, statement=sql[:100]):
                    if sql.startswith('SELECT COUNT(*)'):
                        self.assertLessEqual(self.fastest(sql, took, self.COUNT_MS), self.COUNT_MS, plan)
                        tables = ('studio_codinground', 'studio_sourcefile')
                    elif is_states_count(sql):  # release 4: a whole practice counted, held to its own time
                        bound = self.STATES_MS[state]
                        self.assertLessEqual(self.fastest(sql, took, bound), bound, plan)
                        tables = ('studio_codinground', 'studio_sourcefile')
                    else:
                        tables = ('studio_encounter', 'studio_codinground', 'studio_sourcefile') + (
                            ('studio_sourcerevision',) if 'strpos(' in sql else ())
                        if 'LIMIT 51' in sql:  # a page's or the search's rows: along the practice's own index
                            self.assertTrue('studio_enc_ws_time' in plan or 'studio_enc_ws_queue' in plan, plan[:2000])
                    for table in tables:
                        self.assertNotIn(f'Seq Scan on {table}', plan, plan[:2000])
            # release 4 (lane SV; CONTRACT J7): the new pages, first and later - each rows statement held to its time,
            # none reading a whole rounds or files table, and only a sort by a key the whole practice's own rows
            since = timezone.now() - timedelta(days=1)
            for which, asked, bound in (('finished', {'since': since}, self.WALKED_MS),
                                        ('documents', {'state': 'earlier'}, self.WALKED_MS),
                                        ('documents', {'state': 'ready'}, self.WALKED_MS),
                                        ('documents', {'sort': 'uploaded'}, self.WALKED_MS),
                                        ('documents', {'sort': 'title'}, self.TITLE_MS),
                                        ('documents', {'sort': '-state'}, self.STATE_SORT_MS),
                                        ('documents', {'sort': 'service_date'}, self.DATE_MS)):
                first = customer.list_page(membership, which, **asked)
                for before in (None, first['next']) if first['next'] else (None,):
                    with CaptureQueriesContext(connection) as seen:
                        customer.list_page(membership, which, before, **asked)
                    (sql,) = [item['sql'] for item in seen.captured_queries if 'LIMIT 51' in item['sql']]
                    plan, took = self.explain(sql)
                    best = self.fastest(sql, took, bound)
                    with self.subTest(state=state, page=which, asked=str(asked)[:40], later=before is not None):
                        self.assertLessEqual(best, bound, plan[:2000])
                        keyed = asked.get('sort') not in (None, 'uploaded')
                        for table in ('studio_codinground', 'studio_sourcefile') + (() if keyed else ('studio_encounter',)):
                            self.assertNotIn(f'Seq Scan on {table}', plan, plan[:2000])

    def test_the_addenda_of_18000_dictated_documents_are_listed_with_statistics_or_without(self):
        """Ruling DA-18, the list of the newest addenda. A database restored from a dump has no statistics until its first
        ANALYZE, and PostgreSQL cannot tell there how few of a practice's documents were added to: asked for those, it
        looked for the addenda of every document in turn, for ten seconds and more. One in five has one here; a statement
        still at it after three is stopped, and in either state the whole page takes far under one."""
        tables = ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'studio_sourcerevision',
                  'dictation_dictation', 'dictation_dictationlink')
        with connection.cursor() as cursor:
            for table in tables:
                cursor.execute(f'ALTER TABLE {table} SET (autovacuum_enabled = false)')
        self.addCleanup(self.autovacuum_back, tables)
        self.fresh_files(tables)
        ws, now = f.workspace('Synthetic dictating practice of 18,000'), timezone.now()
        user = f.member(ws)
        bulk_notes(bulk_practice(ws, user, 18000, queue_every=1), user, now - timedelta(hours=1), every=5)
        membership = membership_of(user)
        for state in ('no statistics', 'after ANALYZE'):
            with self.subTest(state=state), transaction.atomic(), connection.cursor() as cursor:
                if state == 'after ANALYZE':
                    cursor.execute(f'ANALYZE {", ".join(tables)}')
                else:  # those an ANALYZE of a test before this one left
                    cursor.execute('DELETE FROM pg_statistic WHERE starelid = ANY(%s::regclass[])', [list(tables)])
                cursor.execute("SET LOCAL statement_timeout = '3s'")
                page = customer.list_page(membership, 'addenda', since=now - timedelta(days=365))
                self.assertEqual((page['total'], len(page['encounters'])), (3600, 50))


class SearchOutdatedPageTests(SearchCase):
    def test_release_1s_page_is_told_to_reload_on_the_search_before_any_read(self):
        f.encounter(self.ws, self.reviewer, title='Synthetic note')
        old = member_client(self.reviewer, **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        before = (Record.objects.count(), models.RateWindow.objects.count())
        answer = old.post(SEARCH, data=json.dumps({'text': 'note'}), content_type='application/json')
        self.assertEqual((answer.status_code, answer.json()), (409, client_contract.OUTDATED))
        self.assertEqual((Record.objects.count(), models.RateWindow.objects.count()), before)


# --- release 4, lane SV (CONTRACT J7): the finished list, the documents list's state filter and sort ----------------

import re  # noqa: E402 - this section's own imports

from django.test import Client  # noqa: E402

def release_3_list_page(membership, which, before=None) -> dict:
    """GET /api/encounters' page as release 3 built it (studio/customer.py at dd92266e2, verbatim): the oracle a page
    asked as release 3 asks it is read against, statement for statement."""
    c = customer
    if which not in ('documents', 'queue', 'recent') or (before is not None and (which == 'recent'
                                                                                  or paging.parse(before) is None)):
        raise ValueError('list_page is given a list and a cursor the API has read.')
    listed = c.live(models.Encounter.objects.filter(workspace_id=membership.workspace_id))
    if which == 'queue':
        listed = c.in_queue(listed)
    page, _cursor = paging.older_than(listed, before)
    size = c.LIST_RECENT_ROWS if which == 'recent' else c.LIST_PAGE_ROWS
    found = list(page.order_by('-created_at', '-pk').values(*c.LIST_FIELDS)[:size if which == 'recent' else size + 1])
    shown = found[:size]
    more = len(found) > size
    total = None
    if which != 'recent' and before is None:
        total = listed.count() if more else len(shown)
    return {'encounters': c.list_rows_of(shown),
            'next': paging.cursor_of(shown[-1]['created_at'], shown[-1]['pk']) if more else None, 'total': total}


def sql_of(call) -> list:
    with CaptureQueriesContext(connection) as seen:
        answer = call()
    return [item['sql'] for item in seen.captured_queries], answer


def signed_in(user, moment, *, ref=None, door=request_meta.CPT, outcome=models.LoginAttempt.SIGNED_IN):
    """A LoginAttempt row of ``user`` at ``moment``, as the door writes one (its reference ``ref``, else a new one)."""
    row = models.LoginAttempt.objects.create(username=user.username, client='192.0.2.10', door=door, outcome=outcome,
                                             succeeded=outcome == models.LoginAttempt.SIGNED_IN,
                                             sign_in_ref=ref or uuid.uuid4())
    models.LoginAttempt.objects.filter(pk=row.pk).update(created_at=moment)
    return row


def session_ref(client):
    """The sign-in reference the test client's session carries (member_client writes one)."""
    return uuid.UUID(client.session[request_meta.SESSION_SIGN_IN_REF])


def finished_round(encounter, moment, *, round_state=Round.DONE):
    """A coding round of ``encounter`` that ended at ``moment`` (written done, failed or cancelled), its state refreshed."""
    rev = encounter.current_revision or revision(encounter, encounter.created_by, 'paste')
    number = Round.objects.filter(encounter=encounter).count() + 1
    made = Round.objects.create(encounter=encounter, revision=rev, number=number,
                                trigger=Round.UPLOAD if number == 1 else Round.ANSWERS, context={}, state=round_state,
                                codes=[{'line': 'L1', 'code': '45385', 'status': 'ready'}], started_at=moment,
                                finished_at=moment if round_state != Round.QUEUED else None)
    customer.state.refresh(encounter)
    return made


class FinishedListTests(ListCase):
    """J7: GET /api/encounters?list=finished - the practice's live documents whose latest coding round was written done
    after the member's previous sign-in, read from the sign-in records (customer.previous_sign_in) - in the list's
    shape, order and cursor, its total on a first page, recorded as member.list with filters.list 'finished'."""

    def setUp(self):
        super().setUp()
        self.now = timezone.now()
        self.before_visit = self.now - timedelta(days=2)  # the previous sign-in
        signed_in(self.reviewer, self.before_visit - timedelta(days=5))  # an older one
        signed_in(self.reviewer, self.before_visit)
        signed_in(self.reviewer, self.now - timedelta(hours=1), ref=session_ref(self.member))  # this session's own

    def document(self, title, *rounds, made=None):
        """A pasted document of the practice made at ``made`` (default: now), with rounds (state, finished at)."""
        enc = f.encounter(self.ws, self.reviewer, title=title)
        revision(enc, self.reviewer, 'paste')
        enc.refresh_from_db()
        for round_state, moment in rounds:
            finished_round(enc, moment, round_state=round_state)
        if made is not None:
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=made)
        return enc

    def test_the_list_is_the_documents_whose_latest_round_finished_since_the_previous_sign_in(self):
        since, day = self.before_visit, timedelta(days=1)
        made = iter(self.now - timedelta(minutes=minutes) for minutes in range(100, 0, -5))
        listed = [
            self.document('Synthetic finished since', (Round.DONE, since + day), made=next(made)),
            self.document('Synthetic finished again since', (Round.DONE, since - day), (Round.DONE, since + day),
                          made=next(made)),
            self.document('Synthetic no codes since', (Round.DONE, since + timedelta(seconds=1)), made=next(made)),
        ]
        for case in (((Round.DONE, since - day),),  # finished before the previous sign-in
                     ((Round.DONE, since),),  # at it, not after it
                     ((Round.DONE, since + day), (Round.QUEUED, since + day)),  # its latest round runs
                     ((Round.DONE, since - day), (Round.FAILED, since + day)),  # its latest round could not finish
                     ((Round.DONE, since - day), (Round.CANCELLED, since + day)),  # its latest round was stopped
                     ()):  # no round: an earlier review
            self.document('Synthetic not listed', *case, made=next(made))
        gone = self.document('Synthetic destroyed note', (Round.DONE, since + day), made=next(made))
        models.Encounter.objects.filter(pk=gone.pk).update(destroyed_at=self.now, title='')
        theirs = f.encounter(self.other_ws, self.outsider, title='Synthetic note of another practice')
        revision(theirs, self.outsider, 'paste')
        theirs.refresh_from_db()
        finished_round(theirs, since + day)
        before = Record.objects.count()
        page = self.page('finished')
        expected = sorted(listed, key=lambda enc: (models.Encounter.objects.get(pk=enc.pk).created_at, enc.pk),
                          reverse=True)
        self.assertEqual([row['id'] for row in page['encounters']], [str(enc.pk) for enc in expected])
        self.assertEqual((page['next'], page['total'], page['workspace']), (None, 3, str(self.ws.pk)))
        record = Record.objects.filter(filters__list='finished').get()
        self.assertEqual(Record.objects.count(), before + 1)
        documents = {row['id']: row for row in self.walk()[0]}
        self.assertEqual(page['encounters'], [documents[row['id']] for row in page['encounters']])  # the list's rows
        self.assertEqual((record.view, record.filters, record.encounter_ids, record.count),
                         (read_audit.MEMBER_LIST, {'list': 'finished', 'before': None},
                          [str(enc.pk) for enc in expected], 3))

    def test_with_no_previous_sign_in_the_list_is_empty_and_claims_nothing(self):
        self.document('Synthetic finished note', (Round.DONE, self.now - timedelta(minutes=5)))
        models.LoginAttempt.objects.exclude(sign_in_ref=session_ref(self.member)).delete()  # a first sign-in
        self.assertEqual(self.page('finished'), {'encounters': [], 'next': None, 'total': 0,
                                                 'workspace': str(self.ws.pk)})
        bare = Client(HTTP_HOST='testserver')  # signed in with no sign-in reference: no sign-in row names it
        bare.force_login(self.reviewer)
        self.assertEqual(self.page('finished', client=bare)['encounters'], [])
        self.assertEqual(Record.objects.filter(filters__list='finished').count(), 2)  # each page still recorded

    def test_the_previous_sign_in_is_the_one_before_this_sessions_own(self):
        since = self.before_visit
        older = member_client(self.reviewer)  # another session, signed in before this one
        signed_in(self.reviewer, since - timedelta(days=1), ref=session_ref(older))
        between = self.document('Synthetic finished between', (Round.DONE, since - timedelta(hours=12)))
        self.document('Synthetic finished long ago', (Round.DONE, since - timedelta(days=6)))
        self.assertEqual([row['id'] for row in self.page('finished', client=older)['encounters']], [str(between.pk)])
        self.assertEqual(self.page('finished')['encounters'], [])  # this session: since the sign-in before its own
        self.assertEqual(customer.previous_sign_in(self.reviewer, session_ref(self.member)), since)
        self.assertEqual(customer.previous_sign_in(self.reviewer, session_ref(older)), since - timedelta(days=5))
        self.assertIsNone(customer.previous_sign_in(self.reviewer, uuid.uuid4()))  # no row names it
        self.assertIsNone(customer.previous_sign_in(self.reviewer, None))
        self.assertIsNone(customer.previous_sign_in(f.member(self.ws), session_ref(self.member)))  # not his ref

    def test_only_a_successful_sign_in_at_the_practices_door_is_a_visit(self):
        since = self.before_visit
        finished = self.document('Synthetic finished note', (Round.DONE, since + timedelta(hours=6)))
        later = since + timedelta(hours=12)
        signed_in(self.reviewer, later, door=request_meta.ADMIN)  # the console's door
        signed_in(self.reviewer, later, outcome=models.LoginAttempt.WRONG_PASSWORD)  # a failed attempt
        signed_in(self.reviewer, later, outcome=models.LoginAttempt.NO_ACCESS)
        signed_in(f.member(self.ws), later)  # another account's
        self.assertEqual([row['id'] for row in self.page('finished')['encounters']], [str(finished.pk)])
        old_release = signed_in(self.reviewer, later)  # an older release's row: its door not recorded
        models.LoginAttempt.objects.filter(pk=old_release.pk).update(door=None, outcome=None)
        self.assertEqual(self.page('finished')['encounters'], [])  # a sign-in after the review finished

    def test_the_list_pages_by_fifty_with_its_cursor_each_document_once(self):
        moment = self.before_visit + timedelta(hours=1)
        made = [self.document(f'Synthetic finished note {n:03d}', (Round.DONE, moment),
                              made=self.now - timedelta(seconds=n)) for n in range(60)]
        joined, pages = self.walk('finished')
        self.assertEqual([row['id'] for row in joined], [str(enc.pk) for enc in made])
        self.assertEqual([len(page['encounters']) for page in pages], [50, 10])
        self.assertEqual((pages[0]['total'], pages[1]['total']), (60, None))
        self.assertEqual(paging.cursor_of(*paging.parse(pages[0]['next'])), pages[0]['next'])  # the list's own cursor
        self.assertEqual(models.RateWindow.objects.filter(scope='list.member').count(), 1)  # the later page counted

    def test_the_finished_list_takes_no_state_and_no_sort(self):
        before = Record.objects.count()
        for query in ('list=finished&state=ready', 'list=finished&sort=title', 'list=finished&sort=-uploaded'):
            with self.subTest(query=query):
                answer = self.member.get(f'{LIST}?{query}')
                self.assertEqual((answer.status_code, answer.json()),
                                 (400, {'error': 'That list is not available.', 'details': {}}))
        self.assertEqual(Record.objects.count(), before)


# --- an addendum signed to a dictated note (ruling DA-18): its document's row, and the list of the newest ---------------

from datetime import datetime, timezone as dt_timezone  # noqa: E402 - this section's own imports

from dictation import models as dm  # noqa: E402
from tests import dictation_support  # noqa: E402
from tests.dictation_support import addendum_to  # noqa: E402
from tests.support import rounds  # noqa: E402


def dictated_note(ws, by, title='Synthetic dictated note', *, made=None):
    """(the document of ``ws`` made of a note ``by`` signed in Dictation, that dictation): with its round and its link, as
    the hand-over writes them; the document made at ``made`` (default: now)."""
    enc = f.encounter(ws, by, title=title)
    rev = revision(enc, by, 'paste')
    coding_round(enc, rev, 'ready')
    if made is not None:
        models.Encounter.objects.filter(pk=enc.pk).update(created_at=made)
    signed = dictation_support.dictation(membership_of(by), state=dm.Dictation.SIGNED)
    dictation_support.handed_over(signed, rev)
    return enc, signed


def bulk_notes(encounters, by, signed_at, *, every):
    """Each of ``encounters`` (bulk_practice's, with a round) made of a note ``by`` signed in Dictation, and an addendum to
    one note in ``every`` signed at ``signed_at``: the rows the lists read, for the statement counts and the plans."""
    one = dictation_support.dictation(membership_of(by), state=dm.Dictation.SIGNED)  # its draft and its name serve all
    marks = {'text_sha256': '0' * 64, 'shown_sha256': '0' * 64, 'signed_by': by, 'signed_at': signed_at}

    def noted(**more):
        return dm.Dictation(workspace_id=one.workspace_id, author=by, attested_by=by, client_key=uuid.uuid4(),
                            attested_at=signed_at, template_id=one.template_id, template_version=one.template_version,
                            template_sha256=one.template_sha256, state=dm.Dictation.SIGNED, signed_at=signed_at, **more)
    notes = dm.Dictation.objects.bulk_create([noted() for _ in encounters], batch_size=2000)
    signatures = dm.NoteSignature.objects.bulk_create(
        [dm.NoteSignature(dictation=note, draft=one.signature.draft, print_name=one.signature.print_name, **marks)
         for note in notes], batch_size=2000)
    dm.DictationLink.objects.bulk_create(
        [dm.DictationLink(dictation=note, signature=signature, revision_id=enc.current_revision_id, text_sha256='0' * 64)
         for enc, note, signature in zip(encounters, notes, signatures)], batch_size=2000)
    dm.Dictation.objects.bulk_create([noted(adds_to=note) for note in notes[::every]], batch_size=2000)


class AddendumRowTests(ListCase):
    """The row of a document made of a dictated note to which an addendum was signed carries when the newest one was
    signed (addendum_signed), in every list and in the search, by one read for the page's dictated documents. No other row
    carries the key, and a page with no dictated document asks what it asked."""
    FIRST, LATER = (datetime(2027, 1, day, 7, 0, tzinfo=dt_timezone.utc) for day in (15, 17))  # the evening before, there

    def test_a_row_says_when_the_newest_addendum_to_its_note_was_signed(self):
        once, first = dictated_note(self.ws, self.reviewer, 'Synthetic note added to once')
        addendum_to(first, self.FIRST)
        twice, second = dictated_note(self.ws, self.reviewer, 'Synthetic note added to twice')
        newest = addendum_to(second, self.LATER)
        addendum_to(second, self.FIRST)
        _begun, third = dictated_note(self.ws, self.reviewer, 'Synthetic note with one begun')
        addendum_to(third)  # not signed: nobody but its doctor is told of it
        dictated_note(self.ws, self.reviewer)
        revision(f.encounter(self.ws, self.reviewer, title='Synthetic pasted note'), self.reviewer, 'paste')
        said = {str(once.pk): '14 Jan 2027, 11:00 PM PST', str(twice.pk): '16 Jan 2027, 11:00 PM PST'}
        customers = rounds.scan_customer()

        def marked(page):
            return {row['id']: row['addendum_signed'] for row in page['encounters'] if 'addendum_signed' in row}
        pages = {which: self.page(which) for which in ('documents', 'queue', 'recent')}
        pages['search'] = self.member.post(SEARCH, data=json.dumps({'text': 'note', 'before': None}),
                                           content_type='application/json').json()
        for name, page in pages.items():
            with self.subTest(list=name):
                self.assertEqual(len(page['encounters']), 4 if name == 'queue' else 5)
                self.assertEqual(marked(page), said)
                self.assertEqual(customers.shape_problems(page, customers.CONTRACT['list']), [])
        dm.Dictation.objects.filter(pk=newest.pk).update(time_zone=dictation_support.NEW_YORK)
        self.assertEqual(marked(self.page()), {**said, str(twice.pk): '17 Jan 2027, 2:00 AM EST'})  # as on its own paper
        dm.Dictation.objects.filter(pk=newest.pk).update(time_zone='')
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):  # no time can be told
            self.assertEqual(marked(self.page()), dict.fromkeys(said))
            self.assertEqual(customers.shape_problems(self.page(), customers.CONTRACT['list']), [])

    def test_one_read_more_and_only_for_a_page_with_a_dictated_document(self):
        membership = membership_of(self.reviewer)

        def asked():
            return len(sql_of(lambda: customer.list_page(membership, 'documents'))[0])
        mixed_practice(self.ws, self.reviewer, 10)
        self.assertEqual(asked(), 3)
        notes = [dictated_note(self.ws, self.reviewer)[1] for _ in range(3)]
        self.assertEqual(asked(), 4)
        for first in notes:
            addendum_to(first, self.FIRST)
        self.assertEqual(asked(), 4)


class AddendaListTests(ListCase):
    """GET /api/encounters?list=addenda - the practice's live documents to whose dictated note an addendum was signed in the
    last seven days, or in as many whole days as reach back to the member's newest sign-in that old
    (customer.addenda_since) - in the list's shape, the one with the newest addendum first, on one page of at most 50 with
    its total and how many days it looks back (since_days), recorded as member.list with filters.list 'addenda' as
    list=finished is (FinishedListTests)."""

    def setUp(self):
        super().setUp()
        self.now = timezone.now()
        self.before_visit = self.now - timedelta(days=9, hours=12)  # the newest sign-in that is seven days old
        signed_in(self.reviewer, self.before_visit - timedelta(days=5))  # an older one
        signed_in(self.reviewer, self.before_visit)
        signed_in(self.reviewer, self.now - timedelta(hours=1), ref=session_ref(self.member))  # this session's own

    def document(self, title, *signed, made=None, ws=None, by=None):
        """A document made of a dictated note, with an addendum signed at each of ``signed`` (None: begun alone)."""
        enc, first = dictated_note(ws or self.ws, by or self.reviewer, title, made=made)
        for moment in signed:
            addendum_to(first, moment)
        return enc

    def test_the_list_is_the_documents_whose_note_was_added_to_since_a_sign_in_seven_days_ago_or_more(self):
        since, day = self.now - timedelta(days=10), timedelta(days=1)  # that sign-in, to the whole day before it
        made = iter(self.now - timedelta(minutes=minutes) for minutes in range(100, 0, -5))
        listed = [self.document('Synthetic note added to just since', since + timedelta(hours=1), made=next(made)),
                  self.document('Synthetic note added to again since', since - day, since + 3 * day, since + 2 * day,
                                made=next(made)),  # once, however many, and by its newest
                  self.document('Synthetic note added to since', since + day, made=next(made))]
        for signed in ((since - day,),  # added to before that
                       (since,),  # at it, not after it
                       (None,),  # begun and not signed: its doctor's alone
                       ()):
            self.document('Synthetic not listed', *signed, made=next(made))
        letter = dictation_support.dictation(membership_of(self.reviewer), state=dm.Dictation.SIGNED)
        addendum_to(letter, since + day)  # a letter, never coded: no document of these lists
        gone = self.document('Synthetic destroyed note', since + day, made=next(made))
        models.Encounter.objects.filter(pk=gone.pk).update(destroyed_at=self.now, title='')
        self.document('Synthetic note of another practice', since + day, ws=self.other_ws, by=self.outsider)
        before = Record.objects.count()
        page = self.page('addenda')
        expected = [str(listed[place].pk) for place in (1, 2, 0)]  # the newest addendum first, not the newest document
        self.assertEqual([row['id'] for row in page['encounters']], expected)
        self.assertEqual((page['next'], page['total'], page['workspace'], page['since_days']),
                         (None, 3, str(self.ws.pk), 10))  # nine and a half since the sign-in
        customers = rounds.scan_customer()
        self.assertEqual(customers.shape_problems(page, customers.CONTRACT['list']), [])
        record = Record.objects.filter(filters__list='addenda').get()
        self.assertEqual(Record.objects.count(), before + 1)
        self.assertEqual((record.view, record.filters, record.encounter_ids, record.count),
                         (read_audit.MEMBER_LIST, {'list': 'addenda', 'before': None}, expected, 3))
        documents = {row['id']: row for row in self.walk()[0]}
        self.assertEqual(page['encounters'], [documents[pk] for pk in expected])  # the documents list's rows
        self.assertTrue(all('addendum_signed' in row for row in page['encounters']))
        finished = self.page('finished')  # and no list but its own names them for it, or says how far it looks back
        self.assertEqual((finished['encounters'], 'since_days' in finished), ([], False))

    def test_a_sign_in_of_the_last_seven_days_never_shortens_what_it_tells(self):
        """A session ends after minutes without use, so the sign-in before this one may be of the same morning."""
        customers, lately = rounds.scan_customer(), timedelta(minutes=1)
        recent, older = (self.document(f'Synthetic note added to {days} days ago', self.now - timedelta(days=days))
                         for days in (6, 8))

        def told(client=None):
            page = self.page('addenda', client=client)
            self.assertEqual(customers.shape_problems(page, customers.CONTRACT['list']), [])
            return [row['id'] for row in page['encounters']], page['total'], page['since_days']
        both, one = [str(recent.pk), str(older.pk)], [str(recent.pk)]
        self.assertEqual(told(), (both, 2, 10))
        for ago in (timedelta(hours=2), timedelta(days=3), timedelta(days=7) - lately):
            signed_in(self.reviewer, self.now - ago)
            self.assertEqual(told(), (both, 2, 10), ago)
        signed_in(self.reviewer, self.now - timedelta(days=7) - lately)  # the first that is seven days old
        self.assertEqual(told(), (one, 1, 8))
        models.LoginAttempt.objects.exclude(sign_in_ref=session_ref(self.member)).delete()  # a first sign-in
        self.assertEqual(told(), (one, 1, 7))
        bare = Client(HTTP_HOST='testserver')  # signed in with no sign-in reference: no sign-in row names it
        bare.force_login(self.reviewer)
        self.assertEqual(told(bare), (one, 1, 7))

    def test_the_days_it_names_are_the_days_it_lists(self):
        """A member who signs in every morning: seven days and an hour ago is said as eight days, and so eight are listed."""
        for days in range(12):
            signed_in(self.reviewer, self.now - timedelta(days=days, hours=1))
        day = timedelta(days=1)
        late, week, older = (self.document(f'Synthetic note added to {ago} ago', self.now - ago)
                             for ago in (2 * day, 7 * day + timedelta(hours=3), 7 * day + timedelta(hours=20)))
        self.document('Synthetic note added to earlier', self.now - 8 * day)
        page = self.page('addenda')
        self.assertEqual(([row['id'] for row in page['encounters']], page['total'], page['since_days']),
                         ([str(enc.pk) for enc in (late, week, older)], 3, 8))

    def test_an_addendum_is_told_of_for_seven_days_from_the_first_sign_in_after_it(self):
        """Signed while the member was away for two weeks; from their return on they sign in twice a day."""
        day = timedelta(days=1)
        models.LoginAttempt.objects.all().delete()
        back = self.now - 20 * day
        enc = self.document('Synthetic note added to in an absence', back - 9 * day)
        signed_in(self.reviewer, back - 14 * day)
        days = {}
        for visit in range(20):  # at their return, twelve hours later, and so on
            moment, ref = back + visit * day / 2, uuid.uuid4()
            signed_in(self.reviewer, moment, ref=ref)
            asked = moment + timedelta(minutes=5)
            signed = customer.previous_sign_in(self.reviewer, ref, asked - 7 * day)
            page = customer.list_page(membership_of(self.reviewer), 'addenda', since=signed, now=asked)
            days[visit / 2] = page['since_days'] if [row['id'] for row in page['encounters']] == [str(enc.pk)] else None
        self.assertEqual({visit: told for visit, told in days.items() if told is not None},
                         {visit / 2: math.ceil(14 + visit / 2 + 5 / 1440) for visit in range(14)})
        for ago, whole in ((None, 7), (7 * day, 7), (7 * day + timedelta(microseconds=1), 8), (14 * day, 14)):
            self.assertEqual(customer.addenda_since(ago and self.now - ago, self.now),
                             (self.now - whole * day, whole), ago)

    def test_the_list_of_the_finished_reviews_asks_as_it_did(self):
        """By the statement it was, which names no such bound."""
        with CaptureQueriesContext(connection) as asked:
            self.page('finished')
            self.page('addenda')
        finished, addenda = (one['sql'] for one in asked.captured_queries if 'AS earlier' in one['sql'])
        self.assertEqual((finished.count(' <= '), addenda.count(' <= ')), (0, 1))

    def test_an_addendum_its_document_was_coded_with_is_not_told_of(self):
        """A release after this one codes a document again together with addenda to its note, and links each to that
        document as the note itself is linked. Of such a one nothing is said; one with no link, or with a link to another
        document, as a release before addenda left it, is told of as ever."""
        older, newer = (self.now - timedelta(days=days) for days in (3, 1))
        apart = f.encounter(self.ws, self.reviewer, title='Synthetic addendum coded as a document of its own')
        said, left = {str(apart.pk): None}, {}
        for told, signed in ((None, {newer: 'with it'}), (older, {older: None}), (older, {older: 'apart'}),
                             (newer, {older: 'with it', newer: None}), (older, {older: None, newer: 'with it'})):
            enc, first = dictated_note(self.ws, self.reviewer)
            said[str(enc.pk)], left[enc] = told and customer.signed_stamp(told, ''), []
            for moment, coded in signed.items():
                added = addendum_to(first, moment)
                if coded:
                    home = apart if coded == 'apart' else enc
                    again = revision(home, self.reviewer, 'paste')
                    dictation_support.handed_over(added, again)
                    coding_round(home, again, 'ready')
                if coded != 'with it':
                    left[enc].append({'id': str(added.pk), 'signed': customer.signed_stamp(moment, '')})
        self.assertEqual({enc: customer.addenda(enc) for enc in left}, left)
        self.assertEqual({row['id']: row.get('addendum_signed') for row in self.page()['encounters']}, said)
        page = self.page('addenda')
        self.assertEqual({row['id']: row['addendum_signed'] for row in page['encounters']},
                         {pk: signed for pk, signed in said.items() if signed})
        self.assertEqual((page['total'], page['encounters'][0]['addendum_signed']), (4, customer.signed_stamp(newer, '')))

    def test_the_list_is_one_page_of_fifty_the_newest_addendum_first_with_its_total(self):
        made = [self.document(f'Synthetic note added to {n:03d}', self.now - timedelta(hours=n + 1),
                              made=self.now - timedelta(days=60 - n)) for n in range(60)]  # the oldest document first
        page = self.page('addenda')
        self.assertEqual([row['id'] for row in page['encounters']], [str(enc.pk) for enc in made[:50]])
        self.assertEqual((page['next'], page['total']), (None, 60))
        before, cursor = Record.objects.count(), self.page('documents')['next']
        self.assertEqual(self.page('addenda', before=cursor, status=400), {
            'error': 'That part of the list could not be read. Open the list again.', 'details': {}})
        self.assertEqual(Record.objects.count(), before + 1)  # the documents page's own: nothing was read for the other
        with self.assertRaises(ValueError):
            customer.list_page(membership_of(self.reviewer), 'addenda', cursor)

    def test_the_list_takes_no_state_and_no_sort(self):
        before = Record.objects.count()
        for query in ('list=addenda&state=ready', 'list=addenda&sort=title', 'list=addenda&sort=-uploaded'):
            with self.subTest(query=query):
                answer = self.member.get(f'{LIST}?{query}')
                self.assertEqual((answer.status_code, answer.json()),
                                 (400, {'error': 'That list is not available.', 'details': {}}))
        self.assertEqual(Record.objects.count(), before)


def sorted_oracle(rows, sort) -> list:
    """``rows`` (list rows, with each document's created_at read again) in ``sort``'s order as J7 defines it: the key in
    the sort's direction - the title lower-cased (code point order, as pg_c_utf8 compares), the state's place in the
    label order (STATE_ORDER), the service date with a document without one last - and rows of an equal key newest
    first; 'uploaded' the exact reverse of today's order."""
    stamps = dict(models.Encounter.objects.filter(pk__in=[row['id'] for row in rows]).values_list('pk', 'created_at'))
    newest = sorted(rows, key=lambda row: (stamps[uuid.UUID(row['id'])], uuid.UUID(row['id'])), reverse=True)
    descending, name = sort.startswith('-'), sort.lstrip('-')
    if name == 'uploaded':
        return newest if descending else newest[::-1]
    # Python's sort is stable, its reverse=True too: rows of an equal key stay newest first in either direction
    if name == 'title':
        return sorted(newest, key=lambda row: row['title'].lower(), reverse=descending)
    if name == 'state':
        order = customer.STATE_ORDER[::-1] if descending else customer.STATE_ORDER
        return sorted(newest, key=lambda row: order.index(row['state']))  # a place, ascending in either direction
    dated = sorted((row for row in newest if row['service_date']), key=lambda row: row['service_date'],
                   reverse=descending)
    return dated + [row for row in newest if not row['service_date']]  # no date last, either way


class StateFilterTests(ListCase):
    """J7: GET /api/encounters?list=documents&state=<state> - the documents whose row shows that state, in today's order
    and cursor, their total on a first page equal to the session's count for it; recorded with filters.state."""

    def test_each_state_lists_the_rows_that_show_it_and_its_total_is_the_sessions_count(self):
        mixed_practice(self.ws, self.reviewer, len(SHAPES) * 5)
        oracle = release_1_order(release_1_list_rows(membership_of(self.reviewer)))
        counts = self.member.get('/api/session').json()['counts']['states']
        for name in customer.COUNT_STATES:
            with self.subTest(state=name):
                pages, before = [], None
                while True:
                    query = f'{LIST}?list=documents&state={name}' + (f'&before={before}' if before else '')
                    answer = self.member.get(query)
                    self.assertEqual(answer.status_code, 200, answer.content[:200])
                    pages.append(answer.json())
                    before = pages[-1]['next']
                    if before is None:
                        break
                joined = [row for page in pages for row in page['encounters']]
                self.assertEqual([row['id'] for row in joined], [row['id'] for row in oracle if row['state'] == name])
                self.assertEqual(pages[0]['total'], counts[name])
                self.assertEqual(paging.parse(pages[0]['next']) is not None, len(joined) > 50)
        self.assertGreater(counts['earlier'], 0)

    def test_the_filter_is_recorded_as_its_fixed_word_and_a_page_asked_as_release_3_asks_it_as_release_3_records_it(self):
        mixed_practice(self.ws, self.reviewer, 30)
        self.page()
        self.page('queue')
        answer = self.member.get(f'{LIST}?list=documents&state=needs_review')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(list(Record.objects.order_by('created_at', 'pk').values_list('filters', flat=True)),
                         [{'list': 'documents', 'before': None}, {'list': 'queue', 'before': None},
                          {'list': 'documents', 'before': None, 'state': 'needs_review'}])

    def test_a_state_not_of_the_vocabulary_empty_twice_or_on_another_list_answers_400_and_records_nothing(self):
        mixed_practice(self.ws, self.reviewer, 10)
        before = (Record.objects.count(), models.RateWindow.objects.count())
        for query in ('state=Ready', 'state=', 'state=queue', 'state=ready&state=reviewed', 'state=destroyed',
                      'list=queue&state=ready', 'list=recent&state=ready', 'list=finished&state=ready',
                      'state=ready_for_review', 'sort=', 'sort=newest', 'sort=title&sort=title', 'sort=Title',
                      'list=queue&sort=title', 'list=recent&sort=-uploaded'):
            with self.subTest(query=query):
                answer = self.member.get(f'{LIST}?{query}')
                self.assertEqual((answer.status_code, answer.json()),
                                 (400, {'error': 'That list is not available.', 'details': {}}))
        self.assertEqual((Record.objects.count(), models.RateWindow.objects.count()), before)

    def test_a_stored_state_none_of_todays_is_found_by_no_state_as_the_queue_leaves_it_out(self):
        # 'earlier' among those words: no document with a round shows it, so one stored as 'earlier' with a round is
        # found by no state filter, counted under none (test_api_customer) and placed last by the state sort
        odd = []
        for stored in ('ready_for_review', customer.EARLIER):
            enc = f.encounter(self.ws, self.reviewer, title=f'Synthetic note with an old stored state {stored}')
            rev = revision(enc, self.reviewer, 'paste')
            Round.objects.create(encounter=enc, revision=rev, number=1, trigger=Round.UPLOAD, context={},
                                 state=Round.DONE, codes=[{'line': 'L1', 'code': '45385', 'status': 'ready'}])
            models.Encounter.objects.filter(pk=enc.pk).update(state=stored)
            odd.append(str(enc.pk))
        today = f.encounter(self.ws, self.reviewer, title='Synthetic note with a state of today')
        revision(today, self.reviewer, 'paste')
        today.refresh_from_db()
        finished_round(today, timezone.now())  # stored 'ready', as its row shows it
        self.assertEqual(models.Encounter.objects.get(pk=today.pk).state, 'ready')
        for name in customer.COUNT_STATES:
            with self.subTest(state=name):
                answer = self.member.get(f'{LIST}?list=documents&state={name}').json()
                wanted = [str(today.pk)] if name == 'ready' else []
                self.assertEqual([row['id'] for row in answer['encounters']], wanted)
        shown = {row['id']: row['state'] for row in self.page()['encounters']}
        self.assertEqual([shown[pk] for pk in odd], ['ready', 'ready'])  # drawn computed, as release 1 draws it
        for sort in ('state', '-state'):  # last, either way: after every state of today
            with self.subTest(sort=sort):
                answer = self.member.get(f'{LIST}?list=documents&sort={sort}').json()
                # today's state first, then the two odd ones, newest first
                self.assertEqual([row['id'] for row in answer['encounters']], [str(today.pk)] + odd[::-1])


class SortTests(ListCase):
    """J7: GET /api/encounters?list=documents&sort=<sort> - every sort's pages joined are the documents in its order
    (sorted_oracle), each once, with its own opaque cursor that holds no title and no date; a later page by title or
    date reads its cursor's row again, and one it cannot read answers 400 before anything is counted or recorded."""

    def walk_sorted(self, sort, client=None, state=None):
        pages, before = [], None
        while True:
            query = f'{LIST}?list=documents&sort={urllib.parse.quote(sort)}'
            query += (f'&state={state}' if state else '') + (f'&before={urllib.parse.quote(before)}' if before else '')
            answer = (client or self.member).get(query)
            self.assertEqual(answer.status_code, 200, answer.content[:300])
            pages.append(answer.json())
            before = pages[-1]['next']
            if before is None:
                return [row for page in pages for row in page['encounters']], pages
            self.assertLessEqual(len(pages), 200)

    def practice(self, count=len(SHAPES) * 6):
        made = mixed_practice(self.ws, self.reviewer, count)
        titles = ('Zebra colonoscopy', 'apple EGD', 'Apple egd', 'banana', '', ' leading space', 'Émile note', '10 polyps',
                  '9 polyps', 'zz', 'ZZ')
        for index, enc in enumerate(made):
            if index < len(titles):
                models.Encounter.objects.filter(pk=enc.pk).update(title=titles[index])
        return release_1_order(release_1_list_rows(membership_of(self.reviewer)))

    def test_each_sort_pages_the_documents_in_its_order_each_once(self):
        oracle = self.practice()
        for sort in customer.LIST_SORTS:
            with self.subTest(sort=sort):
                joined, pages = self.walk_sorted(sort)
                self.assertEqual([row['id'] for row in joined], [row['id'] for row in sorted_oracle(oracle, sort)])
                self.assertEqual(sorted(({key: value for key, value in row.items() if key != 'opens_pdf'} for row in joined),
                                        key=lambda row: row['id']), sorted(oracle, key=lambda row: row['id']))
                self.assertEqual(pages[0]['total'], len(oracle))
                self.assertTrue(all(page['total'] is None for page in pages[1:]))
                self.assertEqual([len(page['encounters']) for page in pages][:-1], [50] * (len(pages) - 1))
                for page in pages[:-1]:
                    if sort == customer.DEFAULT_SORT:
                        self.assertEqual(paging.cursor_of(*paging.parse(page['next'])), page['next'])
                    else:
                        self.assertIsNotNone(customer.read_sorted_cursor(sort, page['next']))
        self.assertEqual(self.walk_sorted('-uploaded')[0], self.walk()[0])  # the default, asked by name

    def test_equal_keys_across_page_edges_appear_once_each_newest_first_whatever_the_plan(self):
        # one title, one state, one date: every key equal, so each sort is today's order; 47 newer documents, then six
        # made in one microsecond - rows 48 to 53, across the page edge - then four older
        moment = timezone.now() - timedelta(days=1)
        made = {}
        for index in range(57):
            enc = models.Encounter.objects.create(id=uuid.UUID(int=index + 1), workspace=self.ws,
                                                  created_by=self.reviewer, title='Synthetic tied note',
                                                  user_values={'service_date': '2026-11-02'})
            coding_round(enc, revision(enc, self.reviewer, 'paste'), 'ready')
            made[enc.pk] = (moment + timedelta(seconds=100 - index) if index < 47 else
                            moment if index < 53 else moment - timedelta(seconds=index))
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=made[enc.pk])
        expected = sorted(made, key=lambda pk: (made[pk], pk), reverse=True)
        self.assertEqual(len({made[pk] for pk in expected[47:53]}), 1)  # the tie straddles the page edge
        for plan in ('the index', 'a sort'):
            with connection.cursor() as cursor:
                for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                    cursor.execute(f'SET {name} = {"on" if plan == "the index" else "off"}')
            try:
                for sort in ('title', '-title', 'state', '-state', 'service_date', '-service_date'):
                    with self.subTest(plan=plan, sort=sort):
                        joined, pages = self.walk_sorted(sort)
                        self.assertEqual([row['id'] for row in joined], [str(pk) for pk in expected])
                        self.assertEqual([len(page['encounters']) for page in pages], [50, 7])
                joined, _pages = self.walk_sorted('uploaded')
                self.assertEqual([row['id'] for row in joined], [str(pk) for pk in reversed(expected)])
            finally:
                with connection.cursor() as cursor:
                    for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                        cursor.execute(f'RESET {name}')

    def test_equal_times_across_the_oldest_first_page_edge_appear_once_each_in_id_order_whatever_the_plan(self):
        # lane SV's refutation round 1 (SV-r1-0-1): a later page of sort=uploaded starts at its cursor's time and leaves
        # out the cursor's tie by id (customer._after) - so here the tie straddles that sort's own page edge, as the
        # test above has it straddle today's: 47 older documents, then six made in one microsecond - rows 48 to 53,
        # oldest first - then four newer
        moment = timezone.now() - timedelta(days=1)
        made = {}
        for index in range(57):
            enc = models.Encounter.objects.create(id=uuid.UUID(int=index + 1), workspace=self.ws,
                                                  created_by=self.reviewer, title='Synthetic tied note')
            made[enc.pk] = (moment - timedelta(seconds=100 - index) if index < 47 else
                            moment if index < 53 else moment + timedelta(seconds=index))
            models.Encounter.objects.filter(pk=enc.pk).update(created_at=made[enc.pk])
        expected = sorted(made, key=lambda pk: (made[pk], pk))
        self.assertEqual(len({made[pk] for pk in expected[47:53]}), 1)  # the tie straddles the page edge
        for plan in ('the index', 'a sort'):
            with connection.cursor() as cursor:
                for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                    cursor.execute(f'SET {name} = {"on" if plan == "the index" else "off"}')
            try:
                with self.subTest(plan=plan):
                    joined, pages = self.walk_sorted('uploaded')
                    self.assertEqual([row['id'] for row in joined], [str(pk) for pk in expected])
                    self.assertEqual([len(page['encounters']) for page in pages], [50, 7])
                    self.assertEqual(customer.read_sorted_cursor('uploaded', pages[0]['next'])[1:],
                                     (moment, expected[49]))  # the first page ends inside the tie
            finally:
                with connection.cursor() as cursor:
                    for name in ('enable_indexscan', 'enable_bitmapscan', 'enable_indexonlyscan'):
                        cursor.execute(f'RESET {name}')

    def test_a_document_that_changes_state_between_pages_moves_alone(self):
        # the state sort's cursor carries the place of its last row, so when that row changes state the next page
        # still starts where the first ended: every document whose state stayed is listed once
        made = mixed_practice(self.ws, self.reviewer, 80)
        first = self.member.get(f'{LIST}?list=documents&sort=state').json()
        last = first['encounters'][-1]
        # the first page ends inside a later state (awaiting_answer: fifth in the label order) of a document with a
        # round; it moves to the first state of the order, before every row the second page still has to show
        self.assertGreater(customer.STATE_ORDER.index(last['state']), customer.STATE_ORDER.index(customer.EARLIER))
        self.assertEqual(customer.STATE_ORDER[0], 'failed')
        models.Encounter.objects.filter(pk=last['id']).update(state='failed')
        shown = {row['id']: row['state'] for row in
                 customer.list_page(membership_of(self.reviewer), 'documents', sort='state')['encounters']}
        self.assertEqual(shown.get(last['id']), 'failed')  # among the first state's rows now, as its row shows it
        second = self.member.get(f'{LIST}?list=documents&sort=state&before={urllib.parse.quote(first["next"])}').json()
        joined = [row['id'] for page in (first, second) for row in page['encounters']]
        self.assertEqual(len(joined), len(set(joined)))
        self.assertEqual(set(joined), {str(enc.pk) for enc in made})

    def test_a_cursor_holds_no_title_or_date_and_is_recorded_as_given(self):
        marker = 'SYNTHETIC-TITLE-MARKER'
        made = mixed_practice(self.ws, self.reviewer, 60, title=marker)
        for sort in ('title', 'service_date', 'state', 'uploaded'):
            first = self.member.get(f'{LIST}?list=documents&sort={sort}').json()
            self.assertNotIn(marker, first['next'])
            self.assertIsNone(re.search(r'\d{4}-\d{2}-\d{2}', first['next']), first['next'])
            second = self.member.get(f'{LIST}?list=documents&sort={sort}&before={urllib.parse.quote(first["next"])}')
            self.assertEqual(second.status_code, 200)
            row = Record.objects.order_by('-created_at', '-pk').first()
            self.assertEqual(row.filters, {'list': 'documents', 'before': first['next'], 'sort': sort})
        for row in Record.objects.all():
            self.assertNotIn(marker, json.dumps(row.filters))
            self.assertIsNone(re.search(r'\d{4}-\d{2}-\d{2}', json.dumps(row.filters)))
        self.assertTrue(made)

    def test_a_cursor_that_cannot_be_read_for_its_sort_answers_400_before_anything_is_counted(self):
        mixed_practice(self.ws, self.reviewer, 60)
        title_next = self.member.get(f'{LIST}?list=documents&sort=title').json()['next']
        state_next = self.member.get(f'{LIST}?list=documents&sort=state').json()['next']
        default_next = self.page()['next']
        _sort, rest = title_next.split('~', 1)
        moment, pk = paging.parse(rest)
        cursor_row = models.Encounter.objects.get(pk=pk)
        theirs = mixed_practice(self.other_ws, self.outsider, 3, title='Synthetic other note')[0]
        their_cursor = f'title~{paging.cursor_of(theirs.created_at, theirs.pk)}'
        shifted = f'title~{paging.cursor_of(moment + timedelta(microseconds=1), pk)}'
        unreadable = {'error': 'That part of the list could not be read. Open the list again.', 'details': {}}
        before = (Record.objects.count(), models.RateWindow.objects.count())
        place, state_rest = state_next.split('~', 2)[1:]
        for sort, cursor in (('title', default_next), ('-uploaded', title_next), ('-title', title_next),
                             ('state', title_next), ('title', state_next), ('state', 'state~' + rest),
                             ('title', their_cursor), ('title', shifted), ('title', 'title~' + rest.upper()),
                             # D572 (N1, the build specification 9.2 (8)): a place past every state's, and one in
                             # three digits - '1{place}' read 10 or 11 once eleven states sorted, both valid places
                             ('state', f'state~{len(customer.STATE_ORDER) + 1}~{state_rest}'),
                             ('state', f'state~1{place}{place}~{state_rest}'), ('state', f'state~~{state_rest}'),
                             ('uploaded', default_next), ('service_date', title_next.replace('title~', 'service_date~x')),
                             ('title', f' {title_next}'), ('title', f'{title_next}~')):
            with self.subTest(sort=sort, cursor=cursor[:40]):
                answer = self.member.get(f'{LIST}?list=documents&sort={urllib.parse.quote(sort)}'
                                         f'&before={urllib.parse.quote(cursor)}')
                self.assertEqual((answer.status_code, answer.json()), (400, unreadable))
        self.assertEqual((Record.objects.count(), models.RateWindow.objects.count()), before)
        # a row destroyed between two pages: its cursor names no live document now
        models.Encounter.objects.filter(pk=cursor_row.pk).update(destroyed_at=timezone.now(), title='')
        answer = self.member.get(f'{LIST}?list=documents&sort=title&before={urllib.parse.quote(title_next)}')
        self.assertEqual((answer.status_code, answer.json()), (400, unreadable))
        # the controls: the cursors read for their own sorts
        for sort, cursor in (('state', state_next), ('-uploaded', default_next)):
            self.assertEqual(self.member.get(f'{LIST}?list=documents&sort={urllib.parse.quote(sort)}'
                                             f'&before={urllib.parse.quote(cursor)}').status_code, 200)

    def test_a_filter_and_a_sort_together_page_the_filtered_rows_in_the_sorts_order(self):
        oracle = self.practice(len(SHAPES) * 8)
        for state, sort in (('ready', 'title'), ('earlier', '-service_date'), ('reviewed', 'uploaded'),
                            ('needs_review', '-state')):
            with self.subTest(state=state, sort=sort):
                joined, pages = self.walk_sorted(sort, state=state)
                wanted = sorted_oracle([row for row in oracle if row['state'] == state], sort)
                self.assertEqual([row['id'] for row in joined], [row['id'] for row in wanted])
                self.assertEqual(pages[0]['total'], len(wanted))


class ReleaseThreePageTests(ListCase):
    """G1 (PLAN §5.5) for the lists: a page asked as release 3 asks it - no state, no sort, a list release 3 serves - is
    read with release 3's statements, byte for byte, and answers release 3's page (release_3_list_page, verbatim)."""

    def test_each_page_release_3_serves_reads_its_statements_and_answers_its_page(self):
        mixed_practice(self.ws, self.reviewer, 120)
        membership = membership_of(self.reviewer)
        first = customer.list_page(membership, 'documents')
        queue = customer.list_page(membership, 'queue')
        for which, before in (('documents', None), ('documents', first['next']), ('queue', None),
                              ('queue', queue['next']), ('recent', None)):
            with self.subTest(list=which, later=before is not None):
                old_sql, old_page = sql_of(lambda: release_3_list_page(membership, which, before))
                new_sql, new_page = sql_of(lambda: customer.list_page(membership, which, before))
                self.assertEqual(new_sql, old_sql)
                self.assertEqual(json.dumps(new_page), json.dumps(old_page))
                explicit = customer.list_page(membership, which, before, sort=customer.DEFAULT_SORT, state=None)
                self.assertEqual(explicit, old_page)


@override_settings(STORAGES=PLAIN_STATIC)
class NewListStatementTests(TestCase):
    """C1's rule for the lists release 4 adds: each page is the same number of statements at 51 documents as at 5,000,
    and at most one more than release 3's 13 per request - the finished list reads the previous sign-in, a later page
    by title or date its cursor's row - and the list builder's own at most 5."""

    @classmethod
    def setUpTestData(cls):
        cls.small_ws, cls.large_ws = f.workspace('Synthetic small practice'), f.workspace('Synthetic large practice')
        cls.small_user, cls.large_user = f.member(cls.small_ws), f.member(cls.large_ws)
        made = (bulk_practice(cls.small_ws, cls.small_user, 51, queue_every=1)  # every one with its round, ready
                + bulk_practice(cls.large_ws, cls.large_user, 5000, queue_every=1))
        cls.finished = timezone.now() - timedelta(hours=1)
        # by the rounds' encounter index (a join in an UPDATE was planned as a nested scan on the fresh tables)
        Round.objects.filter(encounter_id__in=[enc.pk for enc in made]).update(finished_at=cls.finished)
        for user in (cls.small_user, cls.large_user):
            signed_in(user, cls.finished - timedelta(days=1))
        rows_counted()

    def client_of(self, user):
        client = member_client(user)
        signed_in(user, timezone.now() - timedelta(minutes=5), ref=session_ref(client))
        return client

    def statements(self, client, path):
        with CaptureQueriesContext(connection) as seen:
            answer = client.get(path)
        self.assertEqual(answer.status_code, 200, answer.content[:200])
        return len(seen.captured_queries), answer.json()

    def builder(self, user, which, before=None, **asked):
        membership = membership_of(user)
        since = self.finished - timedelta(days=1) if which == 'finished' else None
        with CaptureQueriesContext(connection) as seen:
            customer.list_page(membership, which, before, since=since, **asked)
        return len(seen.captured_queries)

    def test_each_new_page_is_the_same_number_of_statements_at_51_and_5000_documents(self):
        counted = {}
        for name, user in (('small', self.small_user), ('large', self.large_user)):
            client = self.client_of(user)
            seen = {}
            for label, query, asked in (('finished', 'list=finished', {}), ('state', 'state=ready', {'state': 'ready'}),
                                        ('uploaded', 'sort=uploaded', {'sort': 'uploaded'}),
                                        ('title', 'sort=title', {'sort': 'title'}),
                                        ('-state', 'sort=-state', {'sort': '-state'}),
                                        ('service_date', 'sort=service_date', {'sort': 'service_date'})):
                which = 'finished' if label == 'finished' else 'documents'
                seen[f'{label} first'], page = self.statements(client, f'{LIST}?{query}')
                self.assertEqual(len(page['encounters']), 50)
                later = f'{LIST}?{query}&before={urllib.parse.quote(page["next"])}'
                seen[f'{label} later'], _ = self.statements(client, later)
                seen[f'{label} builder first'] = self.builder(user, which, **asked)
                seen[f'{label} builder later'] = self.builder(user, which, page['next'], **asked)
            counted[name] = seen
        self.assertEqual(counted['small'], counted['large'])
        for key, value in counted['large'].items():
            with self.subTest(statements=key):
                self.assertLessEqual(value, 5 if 'builder' in key else 14)
        self.assertEqual(counted['large']['title builder later'], counted['large']['title builder first'])  # no COUNT,
        # but its cursor's row read again


@override_settings(STORAGES=PLAIN_STATIC)
class DictatedListStatementTests(TestCase):
    """A practice whose every document was dictated, each note with a signed addendum: every list page is the same number
    of statements at 51 documents as at 5,000, and one more than an undictated page's - the read of the page's addenda;
    the addenda list's request, of its one page, one more again, for the previous sign-in."""

    @classmethod
    def setUpTestData(cls):
        cls.signed = timezone.now() - timedelta(hours=1)
        cls.users = {}
        for name, count in (('small', 51), ('large', 5000)):
            ws = f.workspace(f'Synthetic {name} dictating practice')
            cls.users[name] = user = f.member(ws)
            bulk_notes(bulk_practice(ws, user, count, queue_every=1), user, cls.signed, every=1)
            signed_in(user, cls.signed - timedelta(days=1))
        rows_counted('dictation_dictation', 'dictation_dictationlink', 'dictation_notesignature')

    def test_each_page_is_the_same_number_of_statements_at_51_and_5000_documents(self):
        counted = {}
        for name, user in self.users.items():
            client, membership, seen = member_client(user), membership_of(user), {}
            signed_in(user, timezone.now() - timedelta(minutes=5), ref=session_ref(client))
            for which, pages in (('documents', ('first', 'later')), ('queue', ('first', 'later')), ('addenda', ('first',))):
                since, before = self.signed - timedelta(days=1), None
                for page in pages:
                    address = f'{LIST}?list={which}' + (f'&before={before}' if before else '')
                    asked, answer = sql_of(lambda: client.get(address))
                    built, made = sql_of(lambda: customer.list_page(membership, which, before, since=since))
                    self.assertEqual((answer.status_code, answer.json()['encounters']), (200, made['encounters']))
                    self.assertEqual([len(made['encounters']), sum('addendum_signed' in row for row in
                                                                   made['encounters'])], [50, 50] if not before else
                                     [min(50, membership.workspace.encounters.count() - 50)] * 2)
                    seen[which, page], before = (len(asked), len(built)), made['next']
            counted[name] = seen
        self.assertEqual(counted['small'], counted['large'])
        built = {key: value[1] for key, value in counted['large'].items()}
        self.assertEqual(built, {(which, page): 5 if page == 'first' else 4 for which, page in built})
        for key, (asked, _built) in counted['large'].items():
            with self.subTest(statements=key):
                self.assertLessEqual(asked, 15 if key[0] == 'addenda' else 14)


class NewListPlanTests(TestCase):
    """At 20,000 documents (one practice of 2,000 among them), each statement of a finished, filtered or sorted page
    reads the practice by an index, and none scans studio_encounter, studio_codinground or studio_sourcefile - the
    sorted pages included, which read the whole practice and sort it. A later page of the oldest-first sort reads the
    index from its cursor, whatever its depth (lane SV's refutation round 1, SV-r1-0-1). Every document with a round was
    dictated, one in five with a signed addendum: the read of a page's addenda is held too, and the list of the newest
    ones, which scan neither the dictations nor the documents' revisions."""

    @classmethod
    def setUpTestData(cls):
        cls.ws = f.workspace('Synthetic planned practice')
        cls.user = f.member(cls.ws)
        others = f.workspace('Synthetic other practices')
        hour_ago = timezone.now() - timedelta(hours=1)
        for ws, user, count in ((cls.ws, cls.user, 2000), (others, f.member(others), 18000)):
            bulk_notes(bulk_practice(ws, user, count)[::3], user, hour_ago, every=5)  # those with a round
        Round.objects.update(finished_at=hour_ago)
        with connection.cursor() as cursor:
            for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'studio_sourcerevision',
                          'dictation_dictation', 'dictation_dictationlink'):
                cursor.execute(f'ANALYZE {table}')

    def plans(self, which, before=None, **asked):
        membership = membership_of(self.user)
        with CaptureQueriesContext(connection) as seen:
            page = customer.list_page(membership, which, before, **asked)
        found = []
        for item in seen.captured_queries:
            with connection.cursor() as cursor:
                # planned for one process: workers sharing the table and workers sharing its index cost nearly the
                # same here, and the dead rows of the tests before this one decided which the planner took
                cursor.execute('SET LOCAL max_parallel_workers_per_gather = 0')
                cursor.execute('EXPLAIN ' + item['sql'])
                found.append((item['sql'], '\n'.join(row[0] for row in cursor.fetchall())))
        return page, found

    def test_every_statement_of_a_new_page_reads_an_index(self):
        since = timezone.now() - timedelta(days=1)
        for which, asked in (('finished', {'since': since}), ('documents', {'state': 'ready'}),
                             ('documents', {'state': 'earlier'}), ('documents', {'sort': 'uploaded'}),
                             ('documents', {'sort': 'title'}), ('documents', {'sort': '-state'}),
                             ('documents', {'sort': 'service_date'})):
            first, _ = self.plans(which, **asked)
            self.assertIsNotNone(first['next'], (which, asked))
            for before in (None, first['next']):
                with self.subTest(list=which, asked=asked, later=before is not None):
                    _page, found = self.plans(which, before, **asked)
                    self.assertEqual(any('"dictation_dictation"."time_zone"' in sql for sql, _plan in found),
                                     asked.get('state') != 'earlier')  # with no round, none of those was dictated
                    for sql, plan in found:
                        added = ('dictation_dictation', 'studio_sourcerevision') if '"dictation_dictation"' in sql else ()
                        # (not the links, one narrow row a note: hashed whole where a probe for each of the page's costs
                        # more, as the read of the page's rounds has them)
                        for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile', *added):
                            self.assertNotRegex(plan, rf'Seq Scan on {table}\b', (sql[:160], plan[:1500]))
                    rows_sql, rows_plan = found[1 if before is not None and asked.get('sort') in (
                        'title', 'service_date') else 0]
                    self.assertIn('LIMIT 51', rows_sql)
                    # the practice's rows by an index of studio_encounter - for today's order or its reverse, along
                    # studio_enc_ws_time; a filter or a key the planner may read by the practice's own index and sort
                    self.assertRegex(rows_plan, r'(?:Index|Index Only|Bitmap Index) Scan(?: Backward)? (?:using|on) '
                                                r'studio_enc')
                    if which == 'finished' or asked.get('sort') == 'uploaded':
                        self.assertTrue('studio_enc_ws_time' in rows_plan, rows_plan[:1500])

    def test_the_list_of_addenda_reads_them_once_and_its_rows_by_their_ids(self):
        page, found = self.plans('addenda', since=timezone.now() - timedelta(days=1))
        self.assertEqual((len(page['encounters']), page['total'], page['next']), (50, 134, None))
        (added, _plan), (rows, _plan) = found[:2]  # the order, the total and the rows' ids are the first one's
        self.assertRegex(added, r'FROM "dictation_dictation" .*"dictation_dictation"\."workspace_id" = .* GROUP BY ')
        self.assertEqual((added.count('SELECT'), rows.count('SELECT')), (1, 1))
        # the page's own and no other, in no order of theirs; which index finds them is the planner's, and near a tie
        self.assertRegex(rows, r'"studio_encounter"\."id" IN \(\'')
        asked = rows.split('"studio_encounter"."id" IN (')[1].split(')')[0]
        self.assertEqual(sorted(re.findall(r"'([0-9a-f]{32})'", asked)),
                         sorted(uuid.UUID(row['id']).hex for row in page['encounters']))
        self.assertNotIn('ORDER BY', rows)
        for sql, plan in found:
            self.assertNotIn('COUNT(', sql)
            for table in ('studio_encounter', 'studio_codinground', 'studio_sourcefile', 'dictation_dictation'):
                self.assertNotRegex(plan, rf'Seq Scan on {table}\b', (sql[:160], plan[:1500]))

    def test_a_later_page_of_the_oldest_first_sort_reads_the_index_from_its_cursor_at_every_depth(self):
        """Lane SV's refutation round 1, SV-r1-0-1: a later page of sort=uploaded read studio_enc_ws_time from the
        practice's oldest document and filtered away every one older than its cursor (page 100 of 6,000 removed 4,950
        rows; a walk of the sort read the practice once a page), as page 2 - all the tests above read - cannot show.
        customer._after now bounds created_at, so the index starts at the cursor, and excludes the cursor's tie rather
        than ORing it, so the planner does not count the bound twice and read the rest of the practice to sort it (the
        bound-then-OR form, measured by the verifier here: bitmaps of 1,501, 1,001 and 501 rows at depths 500, 1,000
        and 1,500). At each depth the page is the next 50 oldest, and its rows statement, by EXPLAIN ANALYZE, is an
        Index Scan of studio_enc_ws_time bounded by created_at, with no Sort, reading at most 52 index entries: the
        page, the one that says a next page exists, and the cursor's own row."""
        membership = membership_of(self.user)
        oldest_first = list(models.Encounter.objects.filter(workspace=self.ws).order_by('created_at', 'pk')
                            .values_list('created_at', 'pk'))
        self.assertEqual(len(oldest_first), 2000)
        for depth in (50, 100, 500, 1000, 1500, 1900, 1950):
            with self.subTest(depth=depth):
                before = 'uploaded~' + paging.cursor_of(*oldest_first[depth - 1])
                with CaptureQueriesContext(connection) as seen:
                    page = customer.list_page(membership, 'documents', before, sort='uploaded')
                self.assertEqual([row['id'] for row in page['encounters']],
                                 [str(pk) for _moment, pk in oldest_first[depth:depth + 50]])
                (rows_sql,) = [item['sql'] for item in seen.captured_queries if 'LIMIT 51' in item['sql']]
                with connection.cursor() as cursor:
                    cursor.execute('EXPLAIN (ANALYZE, TIMING OFF) ' + rows_sql)
                    lines = [row[0] for row in cursor.fetchall()]
                plan = '\n'.join(lines)
                (scan,) = [line for line in lines if ' on studio_encounter' in line]
                self.assertIn('Index Scan using studio_enc_ws_time on studio_encounter', scan, plan)
                self.assertRegex(plan, r'Index Cond: \(\(workspace_id = [^)]*\) AND \(created_at >= ', plan)
                self.assertNotIn('Sort', plan, plan)
                actual = re.search(r'\(actual (?:time=\S+ )?rows=(\d+(?:\.\d+)?) loops=(\d+)\)', scan)
                self.assertIsNotNone(actual, plan)
                self.assertEqual(actual.group(2), '1', plan)
                read = float(actual.group(1)) + sum(
                    float(n) for n in re.findall(r'Rows Removed by Filter: (\d+(?:\.\d+)?)', plan))
                self.assertLessEqual(read, 52, plan)
