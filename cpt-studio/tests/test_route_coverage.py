"""Every route of both urlconfs is classified (release 1, C1 item 10; TEC-9 (7)): its view is marked
studio.read_audit.phi_read(kind) with the kind this file expects - and records it (tests/test_read_audit.py holds each
kind's row) - or is listed in NO_PHI_ROUTES with the reason it reads no PHI. A route whose view is neither fails here,
so a new route cannot reach main unclassified. Lane 4's bundle (D2) is listed as Lane 4's: its stub answers 404 to
everyone until studio/bundle_api.py replaces it, and from then on it must carry its mark. Release 4 (lane S0) adds its
routes the same way, in R4_ROUTES, each with the lane that replaces its stub: a stub (the comment '# R4 stub: lane <ID>
replaces this' directly above its decorators) answers 501 and carries no mark; once its lane replaces it, a read carries
the kind named here and records it, and an act carries no mark. This file is frozen after S0 (the plan's 3.9): every
release 4 route is classified here, finally, now. Synthetic data only."""
import inspect
import re

from django.test import SimpleTestCase
from django.urls import URLResolver, get_resolver
from django.views.decorators.http import require_GET

from studio import read_audit

URLCONFS = ('cptstudio.urls', 'cptstudio.urls_admin')

# Each view that reads PHI, by its dotted name, and the kind its phi_read mark names.
PHI_ROUTES = {
    'studio.api.encounters': read_audit.MEMBER_LIST,
    'studio.api.search_encounters': read_audit.MEMBER_LIST,  # release 2 (R2-20): a page of a search
    'studio.api.encounter_detail': read_audit.MEMBER_DETAIL,
    'studio.api.original': read_audit.MEMBER_DOWNLOAD,  # and member.inline, for view=1
    'studio.api.download_report': read_audit.MEMBER_REPORT_DOWNLOAD,
    'studio.operator.index': read_audit.OPS_LIST,
    'studio.operator.encounter_page': read_audit.OPS_DETAIL,
    'studio.operator.content_open': read_audit.OPS_CONTENT_OPEN,
    'studio.operator.original': read_audit.OPS_ORIGINAL,
    # release 3, the kill switch (R3-13; D-X-69 and the lead's decision 5): its GET, the holds page, lists documents by
    # id and records ops.list naming them; its POST is an act - it sets a hold and answers a redirect, never the list,
    # recording no read (tests/test_answers_api.py holds both)
    'studio.operator.answer_holds': read_audit.OPS_LIST,
    'studio.console.workspace_page': read_audit.OPS_WORKSPACE,
    'studio.console.spending_page': read_audit.OPS_SPENDING,
    'studio.console.activity': read_audit.OPS_ACTIVITY,
    'studio.console.reads': read_audit.OPS_READS,
    # the bulk upload (studio.bulk_api): the practice's documents waiting for their date, or one batch's - titles
    # and the note's own words that state each date - recorded as member.list naming the documents shown
    'studio.bulk_api.bulk_list': read_audit.MEMBER_LIST,
    # Dictation Studio (DS-13; lane A, dictation/views.py): a doctor's own dictations, each read recorded before it is
    # served (tests/test_dictation_reads.py holds each kind's row); the list's address also takes the start (POST), an
    # act answering its new dictation's id and state
    'dictation.views.dictations': read_audit.DICTATION_LIST,
    'dictation.views.detail': read_audit.DICTATION_DETAIL,
    'dictation.views.words': read_audit.DICTATION_DETAIL,  # what was said on a visit (DA-21)
    'dictation.views.audio': read_audit.DICTATION_AUDIO,
    'dictation.views.file_pdf': read_audit.DICTATION_FILE,
    'dictation.views.file_docx': read_audit.DICTATION_FILE,
    # and what its doctors signed that no coded document holds, for the whole practice (D452): the list and its files
    'dictation.practice.index': read_audit.DICTATION_LIST,
    'dictation.practice.signed_file': read_audit.DICTATION_FILE,
}
# Views another lane owns that read PHI: (kind, lane, item). Accepted unmarked only while still that lane's R1 stub.
OTHER_LANES = {
    'studio.bundle_api.encounter_bundle': (read_audit.MEMBER_BUNDLE_DOWNLOAD, 4, 'D2'),
}
# Release 4's routes (lane S0; /home/claude/cpt-r4-20261130/s0/CONTRACT.md): (the kind its view records once its lane
# replaces the stub, or None for an act that reads nothing and answers its own result, the lane). A stub carries no mark.
R4_ROUTES = {
    'studio.billing_api.summary': (read_audit.MEMBER_BILLING, 'BS'),
    'studio.billing_api.activity_csv': (read_audit.MEMBER_BILLING_DOWNLOAD, 'BS'),
    'studio.billing_api.funds_request': (None, 'BS'),  # an owner's act: it answers the request it recorded
    'studio.billing_api.method': (None, 'BS'),  # an owner's act: it answers the practice's billing block
    'studio.billing_console.index': (read_audit.OPS_BILLING, 'BS'),
    'studio.billing_console.export_csv': (read_audit.OPS_BILLING_EXPORT, 'BS'),
    'studio.billing_console.account': (read_audit.OPS_BILLING_ACCOUNT, 'BS'),
    'studio.billing_console.bonus': (None, 'BS'),  # each act answers a redirect (303) to the account's page
    'studio.billing_console.refund': (None, 'BS'),
    'studio.billing_console.method': (None, 'BS'),
    'studio.billing_console.payment': (None, 'BS'),
    'studio.billing_console.credit_limit': (None, 'BS'),
    'studio.console.spending_export': (read_audit.OPS_SPENDING, 'OP'),  # the Spending page's figures as a CSV
}
R4_LANES = {'BS', 'OP'}
ACT = 'an act: it changes something and answers a redirect, a status or the act\'s own result, never a document'
NO_PHI_ROUTES = {
    # the doctors' host
    'studio.views.index': 'the doctors\' app shell: the page and its scripts, and since release 2 (R2-17) the session\'s '
                          'payload - who is signed in, the practice and counts, no document; every document it shows '
                          'comes through the API\'s recorded reads',
    'studio.views.health': 'the service\'s health: no account and no data',
    'studio.views.login_view': 'the sign-in page',
    'studio.views.logout_view': 'signing out: it ends the session and redirects',
    'studio.views.account_security': 'the account\'s own password and sign-ins (Lane 2, B4)',
    'studio.views.logout_everywhere': 'ending the account\'s own sessions (Lane 2, B4)',
    'studio.views.activity_ping': 'the session\'s activity time (Lane 2, B5)',
    'studio.api.session': 'who is signed in, the practice\'s name and specialty, and counts: no document',
    'studio.api.answers': f'{ACT} (the answers a member sends; it answers the new round\'s number)',
    'studio.api.decide': f'{ACT} (one decision; it answers that decision)',
    'studio.api.stop': ACT,
    'studio.api.resume': ACT,
    'studio.api.retry': ACT,
    'studio.api.addenda': f'{ACT} (a dictated note coded again with its signed addenda; it answers the new round)',
    # D572: a member's choice not to code a document the specialty check stopped (studio.specialty.leave)
    'studio.api.not_coded': f"{ACT} (a member's choice not to code a document the specialty check stopped; it answers "
                            "the new state)",
    'studio.api.create_report': f'{ACT} (a report is made; its content is read through download_report, recorded)',
    'studio.api.members': 'the practice\'s people - names, roles, access and last sign-in - and no document (C4)',
    'studio.api.member_access': f'{ACT} (one person\'s access in this practice; C4)',
    'studio.api.practice_time_zone': 'the practice\'s time zone and the ones on offer, and an owner\'s act that sets it '
                                     '(DA-27): no document',
    'studio.bulk_api.bulk_dates': f'{ACT} (a person\'s dates for the documents waiting for theirs and the files left '
                                  'out; it answers each item\'s outcome by id, never a document)',
    # the console (both hosts; it answers only on the admin host)
    'studio.operator.reconcile': ACT,
    'studio.operator.retry': ACT,
    'studio.operator.release_holds': ACT,
    'studio.operator.release_answers': f'{ACT} (every standing answer hold released with a note; release 3, R3-13: ids '
                                       'and counts only)',
    'studio.console.people': 'the accounts, their roles and access: no document',
    'studio.console.add_person': f'{ACT} (the new person\'s one-time password; a refusal answering a practice\'s page '
                                 'records that read as ops.workspace first)',
    'studio.console.set_role': f'{ACT} (a refusal answering a practice\'s page records that read first)',
    'studio.console.reset_password': f'{ACT} (the new one-time password; a refusal records a practice\'s page first)',
    'studio.console.set_access': f'{ACT} (a refusal answering a practice\'s page records that read first)',
    'studio.console.unlock_sign_in': f'{ACT} (a sign-in delay cleared; B1)',
    'studio.console.remove_passkeys': f'{ACT} (the passkeys a person signs documents with removed; a refusal answering '
                                      'a practice\'s page records that read first)',
    'studio.console.workspaces': 'the practices with their counts: no document',
    'studio.console.create_workspace': ACT,
    # D572: a specialty added to or removed from a practice (studio.specialty.change)
    'studio.console.specialties': f'{ACT} (a refusal answering a practice\'s page records that read first)',
    'studio.console.practice_time_zone': f'{ACT} (a refusal answering a practice\'s page records that read first)',
    'studio.console.sign_ins': 'sign-in attempts - names of accounts, addresses and outcomes - and no document',
    'studio.second_factor_views.keys': 'the operator\'s own security keys (Lane 2, B2)',
    # the admin host's own routes
    'studio.views.admin_home': 'a redirect to the console or the sign-in',
    'studio.views.admin_ops_slash': 'a redirect to /ops/',
    'studio.views.admin_login_view': 'the operator sign-in page',
    'studio.second_factor_views.second_factor': 'the second factor at sign-in (Lane 2, B2)',
    'studio.second_factor_views.second_factor_options': 'the second factor\'s challenge (Lane 2, B2)',
    'studio.second_factor_views.enrol': 'enrolling a key with a setup code (Lane 2, B2)',
    'studio.second_factor_views.enrol_options': 'the enrolment\'s challenge (Lane 2, B2)',
    'studio.second_factor_views.recovery': 'a recovery code at sign-in (Lane 2, B2)',
    # Dictation Studio (DS-10; lane A routes them, dictation/urls.py, behind dictation.access's gate): every act answers
    # ids, states, counts and sha256 values only (DS-D-41; tests/test_dictation_api.py's canary); text reaches the page
    # only through the recorded reads above
    'dictation.page.page': 'Dictation Studio\'s page shell (lane P): the page timer and the library\'s types and speaking '
                           'cues, no PHI; every dictation it shows comes through the recorded reads',
    'dictation.views.segments': f'{ACT} (a piece of the recording stored; it answers its id, index, size and sha256)',
    'dictation.views.finish': f'{ACT} (the recording closed and its transcription queued; ids, counts and a sha256)',
    'dictation.views.transcript': f'{ACT} (the confirmed words stored and the note queued; ids, counts and a sha256)',
    'dictation.views.transcribe_again': f'{ACT} (a failed transcription queued again; ids and the state)',
    'dictation.views.discard': f'{ACT} (an unsigned dictation removed; it answers its id)',
    # lane B's B2 (Auto mode, the lead's D777): the doctor's choice of an Auto dictation's note type
    'dictation.views.choose_type': f'{ACT} (the note type the doctor chose stored and its note queued; ids and '
                                   'the state)',
    'dictation.views.print_name': f'{ACT} (the doctor\'s own name to print stored; it answers the row\'s id, never the '
                                  'name)',
    'dictation.views_note.note_edit': f'{ACT} (the doctor\'s act on the note appended; ids and counts)',
    'dictation.views_note.write_again': f'{ACT} (the note queued to be written again; ids and the state)',
    'dictation.views_note.by_hand': f'{ACT} (the doctor\'s confirmed words made the document; ids and the state)',
    'dictation.views_note.check_again': f'{ACT} (one more check of the note queued; ids and the state)',
    'dictation.views_note.sign_options': 'the challenge a signature\'s passkey answers: random bytes and the ids of the '
                                         'doctor\'s own passkeys, never the note',
    'dictation.views_note.sign': f'{ACT} (the note signed and handed to coding; ids, counts and sha256 values)',
    'dictation.letterhead.practice_details': 'the practice\'s name, address, phone and fax as its documents print them',
    'dictation.views_passkeys.passkeys': 'the doctor\'s own passkeys - the names they gave them and when each was made '
                                         'and used - and one more kept: no document',
    'dictation.views_passkeys.options': 'the challenge of a passkey being set up: random bytes and ids',
}
STUB_COMMENT = re.compile(r'# R1 stub: Lane (\d) replaces this \(([A-Z]\d+)\)\n')
R4_STUB_COMMENT = re.compile(r'# R4 stub: lane ([A-Z]{2}) replaces this\n')
RECORDING = re.compile(r'\b(?:_recorded|_record|read_audit\.record)\(')


def chain(callback):
    """The callback a URL resolves to, then every function it wraps (functools.wraps' __wrapped__), outermost first."""
    layers = [callback]
    while hasattr(layers[-1], '__wrapped__'):
        layers.append(layers[-1].__wrapped__)
    return layers


def mark_of(callback):
    """The phi_read kind anywhere in ``callback``'s chain, or None."""
    return next((read_audit.read_kind(layer) for layer in chain(callback) if read_audit.read_kind(layer)), None)


def r4_stub_lane(callback):
    """The lane named by the release 4 stub comment directly above the view's decorators, or None once replaced."""
    stub = R4_STUB_COMMENT.fullmatch(inspect.getcomments(inspect.unwrap(callback)) or '')
    return stub.group(1) if stub else None


# The release 4 stub reader's own cases (S0's repair of its review's finding 2): views made here, never a view a lane
# replaces - the reader shown on S0's stubs would fail the day a lane replaced one, forcing that lane into this frozen
# file. Each is decorated as a stub is; only the first stands under a stub's comment alone.

# R4 stub: lane BS replaces this
@require_GET
def _case_stub(request):
    return None


# R4 stub: lane OP replaces this (an item)
@require_GET
def _case_longer_comment(request):
    return None


# A view's own comment.
# R4 stub: lane BS replaces this
@require_GET
def _case_comment_above_the_stubs(request):
    return None


@require_GET
def _case_no_comment(request):
    return None
def _patterns(patterns, prefix=''):
    """(route, pattern) for every route of ``patterns``, an included URLconf's routes too (Dictation Studio's is
    included from cptstudio/urls.py: DS-10), each route with its include's prefix."""
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            yield from _patterns(pattern.url_patterns, prefix + str(pattern.pattern))
        else:
            yield prefix + str(pattern.pattern), pattern


def routes():
    """(urlconf, route, the view's dotted name, the callback) for every route of both urlconfs."""
    out = []
    for urlconf in URLCONFS:
        for route, pattern in _patterns(get_resolver(urlconf).url_patterns):
            view = inspect.unwrap(pattern.callback)
            out.append((urlconf, route, f'{view.__module__}.{view.__qualname__}', pattern.callback))
    return out


class RouteCoverageTests(SimpleTestCase):
    def test_every_route_is_marked_with_its_kind_or_listed_as_reading_no_phi(self):
        seen = set()
        for urlconf, route, name, callback in routes():
            seen.add(name)
            mark = mark_of(callback)
            with self.subTest(urlconf=urlconf, route=route, view=name):
                if name in PHI_ROUTES:
                    self.assertEqual(mark, PHI_ROUTES[name])
                elif name in OTHER_LANES:
                    kind, lane, item = OTHER_LANES[name]
                    stub = STUB_COMMENT.fullmatch(inspect.getcomments(inspect.unwrap(callback)) or '')
                    if stub is None:  # replaced by its lane: it must carry its mark from then on
                        self.assertEqual(mark, kind)
                    else:
                        self.assertEqual((int(stub.group(1)), stub.group(2)), (lane, item))
                        self.assertIsNone(mark)
                elif name in R4_ROUTES:
                    kind, lane = R4_ROUTES[name]
                    stub = r4_stub_lane(callback)
                    if stub is None:  # replaced by its lane: a read carries its kind, an act none
                        self.assertEqual(mark, kind)
                    else:
                        self.assertEqual(stub, lane)
                        self.assertIsNone(mark, 'a release 4 stub carries no phi_read mark')
                else:
                    self.assertIn(name, NO_PHI_ROUTES, 'a route that is neither marked phi_read nor listed in '
                                                       'NO_PHI_ROUTES with a reason')
                    self.assertIsNone(mark, 'a view listed as reading no PHI carries a phi_read mark')
        # no entry names a view that no longer has a route (a stale entry would hide a removed classification)
        self.assertEqual(set(PHI_ROUTES) - seen, set())
        self.assertEqual(set(NO_PHI_ROUTES) - seen, set())
        self.assertEqual(set(OTHER_LANES) - seen, set())
        self.assertEqual(set(R4_ROUTES) - seen, set())
        # one classification per view
        self.assertEqual(set(R4_ROUTES) & (set(PHI_ROUTES) | set(NO_PHI_ROUTES) | set(OTHER_LANES)), set())
        self.assertLessEqual({lane for _kind, lane in R4_ROUTES.values()}, R4_LANES)

    def test_every_kind_is_routed_and_every_reason_is_a_sentence(self):
        kinds = set(PHI_ROUTES.values()) | {kind for kind, _lane, _item in OTHER_LANES.values()} | {
            kind for kind, _lane in R4_ROUTES.values() if kind is not None} | {
            read_audit.MEMBER_INLINE}  # api.original's view=1
        self.assertEqual(kinds, set(read_audit.VIEW_KINDS))
        for name, reason in NO_PHI_ROUTES.items():
            with self.subTest(view=name):
                self.assertGreater(len(reason.split()), 2)

    def test_every_marked_view_records_its_read(self):
        # the marks are honest: each marked view's own code writes its row (each kind's row is held behaviourally in
        # tests/test_read_audit.py; this catches a view marked and never recording)
        for _urlconf, route, name, callback in routes():
            replaced_read = name in R4_ROUTES and R4_ROUTES[name][0] is not None and r4_stub_lane(callback) is None
            if name in PHI_ROUTES or replaced_read:
                with self.subTest(route=route, view=name):
                    self.assertRegex(inspect.getsource(inspect.unwrap(callback)), RECORDING)

    def test_the_detector_finds_a_mark_through_every_wrapper(self):
        from django.views.decorators.http import require_GET
        from studio.hosts import signed_out_to_sign_in
        from studio.operator import _methods, operator_view

        def fresh():  # phi_read marks the function it is given, so each case gets its own
            def view(request):
                return None
            return view
        marked = signed_out_to_sign_in(operator_view(_methods('GET')(read_audit.phi_read(read_audit.OPS_LIST)(fresh()))))
        self.assertEqual(mark_of(marked), read_audit.OPS_LIST)
        self.assertEqual(mark_of(require_GET(read_audit.phi_read(read_audit.MEMBER_DETAIL)(fresh()))),
                         read_audit.MEMBER_DETAIL)
        self.assertIsNone(mark_of(signed_out_to_sign_in(operator_view(_methods('GET')(fresh())))))

    def test_the_release_4_stub_reader_reads_only_its_own_comment(self):
        # the reader is shown on this file's own views (above), so no lane's replacement of a stub can change it: a
        # stub's comment standing alone above its decorators names its lane; a longer comment, a comment above it, or
        # none names no lane
        self.assertEqual(r4_stub_lane(_case_stub), 'BS')
        for view in (_case_longer_comment, _case_comment_above_the_stubs, _case_no_comment):
            with self.subTest(view=view.__name__):
                self.assertIsNone(r4_stub_lane(view))
        self.assertIsNone(R4_STUB_COMMENT.fullmatch('# R4 stub: lane BS replaces this (an item)\n'))
        self.assertIsNone(R4_STUB_COMMENT.fullmatch('# R4 stub: lane B replaces this\n'))
