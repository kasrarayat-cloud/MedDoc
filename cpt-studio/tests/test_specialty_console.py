"""D572 (the build specification 8.7, 3.2, 3.3 and 5.6): a practice of several specialties, as the console makes it and
every page names it. The console's act adds or removes a specialty - a recent second factor, who asked, provisioning's
lock, an audit row naming the slug - and refuses an unknown slug, a closed practice, one it already codes, its first,
and one it does not code, writing nothing; its card and the workspaces list name every specialty. The label joins one,
two and three names; the session names them all at no statement more (the shell's gate) and reads exactly as before for
a practice of one; the report prints them; the console's Specialty check card shows the document's words only with the
content open, and the check's runs labelled and costed. Ruling R2 (the owner's D960): an anesthesia practice is never
mixed with another specialty, both ways, and a practice of several others is as before. Synthetic data only."""
import html
import re
import time
from unittest import mock

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import console, customer, jobs, models, request_meta, specialty
from studio.fable import specialty as fs
from studio.management.commands import provision
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_anesthesia_mode import anesthesia_workspace

PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
GI, ORTHO, VEIN, BARIATRICS = f.GI, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS
EYES = f.EYES  # main's D1120, merged into the anesthesia build at S6
NEURO, ANESTHESIA = f.NEUROSURGERY, f.ANESTHESIA
TWO = 'Vascular surgery (vein) and Bariatrics (weight loss)'
KNEE = 'right total knee arthroplasty, cemented'


@override_settings(STORAGES=PLAIN_STATIC)
class ConsoleTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.practice = f.workspace('Synthetic vein clinic', slug=VEIN)
        self.console = ops.admin_client(f.user('platform-operator'))

    def act(self, act, slug, requested_by='Synthetic practice contact, ticket 4411', client=None, practice=None):
        practice = practice or self.practice
        return (client or self.console).post(f'/ops/workspaces/{practice.pk}/specialties',
                                             {'act': act, 'specialty': slug, 'requested_by': requested_by})

    def added(self):
        return models.Workspace.objects.get(pk=self.practice.pk).added_specialties

    @override_settings(SPECIALTY_CHECK='on')  # REPAIR-1, TEN-3: the done notices are the switch's; 'on' says 7.6's
    def test_add_and_remove(self):
        taken = []
        original = console._lock

        def counted():
            taken.append(True)
            original()
        with mock.patch.object(console, '_lock', counted):
            answer = self.act('add', BARIATRICS)
        self.assertEqual((answer.status_code, answer['Location']),
                         (303, f'/ops/workspaces/{self.practice.pk}?done=specialty-added'))
        self.assertEqual((self.added(), taken), ([BARIATRICS], [True]))  # under provisioning's lock
        event = models.AuditEvent.objects.get(workspace=self.practice, event='operator.specialty_added')
        self.assertEqual(event.data, {'category': BARIATRICS, 'requested_by': 'Synthetic practice contact, ticket 4411'})
        self.assertEqual(event.actor.username, 'platform-operator')
        page = self.console.get(f'/ops/workspaces/{self.practice.pk}?done=specialty-added').content.decode()
        self.assertIn(specialty.ADDED_DONE.replace("'", '&#x27;'), page)
        self.assertIn(f'<p class="lead">{TWO} · ', page)
        self.assertIn('<li>Vascular surgery (vein) (first specialty: it stays)</li>', page)
        self.assertIn('<input type="hidden" name="specialty" value="bariatrics-weight-loss">', page)  # its Remove form
        self.assertIn('<option value="orthopedic-surgery">Orthopedic Surgery</option>', page)  # one to add
        self.assertNotIn('<option value="bariatrics-weight-loss">', page)  # never one it codes
        listed = self.console.get('/ops/workspaces').content.decode()
        self.assertIn(f'<td><a href="/ops/workspaces/{self.practice.pk}">Synthetic vein clinic</a></td><td>{TWO}</td>',
                      listed)
        # a third, then each refusal - written nothing
        self.assertEqual(self.act('add', GI).status_code, 303)
        self.assertEqual(self.added(), [BARIATRICS, GI])
        before = models.AuditEvent.objects.count()
        for act, slug, status, sentence in (
                ('add', 'dermatology', 400, specialty.CHOOSE_SPECIALTY),
                ('rename', BARIATRICS, 400, specialty.CHOOSE_SPECIALTY),
                ('add', BARIATRICS, 409, 'This practice already codes Bariatrics (weight loss).'),
                ('add', VEIN, 409, 'This practice already codes Vascular surgery (vein).'),
                ('remove', VEIN, 409, "Vascular surgery (vein) is this practice's first specialty, so it stays."),
                ('remove', ORTHO, 409, 'This practice does not code Orthopedic Surgery.')):
            with self.subTest(act=act, slug=slug):
                refused = self.act(act, slug)
                self.assertEqual(refused.status_code, status)
                self.assertIn(sentence.replace("'", '&#x27;'), refused.content.decode())
        self.assertEqual(self.added(), [BARIATRICS, GI])
        refused = self.act('add', ORTHO, requested_by='')
        self.assertEqual(refused.status_code, 400)
        self.assertIn('Requested by is required.', refused.content.decode())
        self.assertEqual(models.AuditEvent.objects.filter(event__startswith='operator.specialty').count(), 2)
        self.assertEqual(models.AuditEvent.objects.count() - before, 0)  # a refusal writes no audit row
        # removal keeps the order of the rest
        self.assertEqual(self.act('remove', BARIATRICS).status_code, 303)
        self.assertEqual(self.added(), [GI])
        removed = models.AuditEvent.objects.get(workspace=self.practice, event='operator.specialty_removed')
        self.assertEqual(removed.data['category'], BARIATRICS)
        self.assertEqual(self.act('remove', GI).status_code, 303)
        self.assertIsNone(self.added())  # none added: NULL, as an earlier release writes it
        # a closed practice's specialties do not change
        models.Workspace.objects.filter(pk=self.practice.pk).update(closed_at=models.Workspace.objects.get(
            pk=self.practice.pk).created_at)
        closed = self.act('add', ORTHO)
        self.assertEqual(closed.status_code, 409)
        self.assertIn('This practice is closed, so its specialties do not change.', closed.content.decode())
        self.assertIsNone(self.added())

    def test_the_act_needs_a_recent_second_factor_and_an_operator(self):
        session = self.console.session
        session[request_meta.SESSION_SECOND_FACTOR_AT] = int(time.time()) - 24 * 3600
        session.save()
        answer = self.act('add', BARIATRICS)
        self.assertEqual(answer.status_code, 303)
        self.assertTrue(answer['Location'].startswith('/login/second-factor?'))
        self.assertIsNone(self.added())
        member = self.client_for(self.reviewer, HTTP_HOST=settings.ADMIN_HOST)
        refused = self.act('add', BARIATRICS, client=member)  # a member: the console's gate, never the act
        self.assertIn(refused.status_code, (303, 404))
        self.assertNotIn('specialties', refused.get('Location', ''))
        self.assertIsNone(self.added())
        self.assertFalse(models.AuditEvent.objects.filter(event__startswith='operator.specialty').exists())

    def test_label_joins_one_two_and_three(self):
        practice = models.Workspace.objects.select_related('category').get(pk=self.practice.pk)
        self.assertEqual((specialty.label(practice), specialty.held(practice)), ('Vascular surgery (vein)', [VEIN]))
        for added, label, held in (([BARIATRICS], TWO, [VEIN, BARIATRICS]),
                                   ([BARIATRICS, GI], 'Vascular surgery (vein), Bariatrics (weight loss) and '
                                                      'Gastroenterology', [VEIN, BARIATRICS, GI]),
                                   ([GI, BARIATRICS, ORTHO], 'Vascular surgery (vein), Gastroenterology, Bariatrics '
                                                             '(weight loss) and Orthopedic Surgery',
                                    [VEIN, GI, BARIATRICS, ORTHO]),
                                   # anything else in the column is read as not added
                                   ([VEIN, 'dermatology', 7, BARIATRICS, BARIATRICS], TWO, [VEIN, BARIATRICS]),
                                   ('vascular', 'Vascular surgery (vein)', [VEIN])):
            with self.subTest(added=added):
                practice.added_specialties = added
                self.assertEqual((specialty.label(practice), specialty.held(practice)), (label, held))
        practice.added_specialties = [BARIATRICS, GI]
        self.assertEqual(specialty.practice(practice), [(GI, 'Gastroenterology'), (VEIN, 'Vascular surgery (vein)'),
                                                        (BARIATRICS, 'Bariatrics (weight loss)')])  # SUBJECTS order

    def test_every_console_page_names_every_specialty(self):
        # REPAIR-1, TEN-2: the People row, the People page's add-person choice and Spending by workspace named the
        # practice's first specialty alone
        self.assertEqual(self.act('add', BARIATRICS).status_code, 303)
        member = f.member(self.practice)
        people = self.console.get('/ops/people').content.decode()
        self.assertIn(f'Synthetic vein clinic</a><br><span class="muted">{TWO}</span>', people)
        self.assertIn(f'>Synthetic vein clinic · {TWO}</option>', people)
        enc = f.encounter(self.practice, member, service_date='2026-11-02', insurance='medicare', title='Synthetic')
        revision = f.paste(enc, member, text='SYNTHETIC NOTE\nProcedure: venous duplex study of the left leg.\n')
        models.ProviderRun.objects.create(
            encounter=enc, revision=revision, provider=jobs.PROVIDER, adapter_version=jobs.ADAPTER_VERSION,
            request_sha256='0' * 64, request_body={}, contexts=[], state=models.ProviderRun.SUCCEEDED, sent=True,
            purpose=jobs.READER, response_bytes=b'{}', scope={}, usage=f.usage())
        spending = self.console.get('/ops/spending').content.decode()
        self.assertIn(f'Synthetic vein clinic</a></td><td>{TWO}</td>', spending)
        with CaptureQueriesContext(connection) as seen:
            console.spending()
        one_specialty = len(seen.captured_queries)
        models.Workspace.objects.filter(pk=self.practice.pk).update(added_specialties=None)
        with CaptureQueriesContext(connection) as seen:
            console.spending()
        self.assertEqual(len(seen.captured_queries), one_specialty)  # the label costs no statement

    def test_the_card_and_the_notices_say_what_the_switch_does(self):
        # REPAIR-1, TEN-3: under 'off' or 'record' the card said documents are checked and the notice that they are
        # stopped; with 'off' nothing is checked, with 'record' nothing is stopped
        on_line = ("Documents are checked before coding against every specialty listed here. Adding or removing one "
                   "changes no document already checked: a stopped document keeps waiting for the practice's choice.")
        expected = {
            'on': (on_line, specialty.ADDED_DONE, specialty.REMOVED_DONE),
            'record': ("The specialty check only records on this installation: documents are checked against every "
                       "specialty listed here, and none is stopped.",
                       "The specialty was added. The specialty check only records on this installation, so no "
                       "document is stopped. Documents stopped before keep waiting for the practice's choice.",
                       "The specialty was removed. Documents already coded keep their codes. The specialty check only "
                       "records on this installation, so no document is stopped."),
            'off': ("The specialty check is off on this installation: no document is checked against these "
                    "specialties.",
                    "The specialty was added. The specialty check is off on this installation, so no document is "
                    "checked. Documents stopped before keep waiting for the practice's choice.",
                    "The specialty was removed. Documents already coded keep their codes. The specialty check is off "
                    "on this installation, so no document is checked."),
        }
        for mode, (line, added, removed) in expected.items():
            with self.subTest(mode=mode), override_settings(SPECIALTY_CHECK=mode):
                practice = f.workspace(f'Synthetic vein clinic {mode}', slug=VEIN)
                self.assertEqual(self.act('add', BARIATRICS, practice=practice).status_code, 303)
                page = html.unescape(self.console.get(f'/ops/workspaces/{practice.pk}?done=specialty-added')
                                     .content.decode())
                self.assertIn(line, page)
                self.assertIn(added, page)
                self.assertEqual(self.act('remove', BARIATRICS, practice=practice).status_code, 303)
                page = html.unescape(self.console.get(f'/ops/workspaces/{practice.pk}?done=specialty-removed')
                                     .content.decode())
                self.assertIn(line, page)
                self.assertIn(removed, page)
                for other_mode, texts in expected.items():
                    if other_mode != mode:
                        self.assertNotIn(texts[0], page)


@override_settings(STORAGES=PLAIN_STATIC)
class NameRuleTests(r.CustomerCase, TestCase):
    """REPAIR-1, TEN-1 (D575's F1-1, left to this work): a Gastroenterology practice could be created as 'Bariatrics',
    'Vein', 'Vascular Surgery' or 'Weight Loss Center' - only another specialty's whole name was refused. The rule,
    decided by principle and not by a list of words (D568): a specialty's names are its whole name and each part of it
    - the words before its bracket and the words inside - read word by word; a new practice's name that holds another
    specialty's name as whole words is refused unless it also holds one of its own specialty's names, so a practice of
    several specialties may still be named after them all. The console and provisioning read it alike."""

    def setUp(self):
        super().setUp()
        self.console = ops.admin_client(f.user('platform-operator'))
        self.categories = {slug: f.workspace(f'Synthetic seed {index}', slug=slug).category
                           for index, slug in enumerate((GI, VEIN, BARIATRICS, ORTHO))}

    def create(self, name, slug):
        return self.console.post('/ops/workspaces/new', {'name': name, 'category': str(self.categories[slug].pk),
                                                         'requested_by': 'Synthetic practice contact, ticket 4412'})

    def test_another_specialtys_short_name_is_refused(self):
        for name, slug, named in (('Bariatrics', GI, 'Bariatrics (weight loss)'),
                                  ('Vein', GI, 'Vascular surgery (vein)'),
                                  ('Vascular Surgery', GI, 'Vascular surgery (vein)'),
                                  ('Weight Loss Center', GI, 'Bariatrics (weight loss)'),
                                  ('West Vein Clinic', GI, 'Vascular surgery (vein)'),
                                  ('Vascular-Surgery Partners', BARIATRICS, 'Vascular surgery (vein)'),
                                  ('Gastroenterology Associates', BARIATRICS, 'Gastroenterology'),
                                  ('North Orthopedic Surgery Group', VEIN, 'Orthopedic Surgery')):
            with self.subTest(name=name):
                refused = self.create(name, slug)
                self.assertEqual(refused.status_code, 409)
                category = self.categories[slug]
                sentence = f'{name!r} names the {named} specialty, and this workspace is {category.name}.'
                self.assertIn(sentence.replace("'", '&#x27;'), refused.content.decode())
                self.assertFalse(models.Workspace.objects.filter(name=name).exists())
                problem = provision._new_name_problem(name, slug, category)
                self.assertEqual(problem, f'{name!r} names the {named} specialty, and this run is for {category.name}.')

    def test_a_name_that_names_its_own_specialty_too_or_none_is_allowed(self):
        for name, slug in (('Vein and Weight Loss Center', VEIN), ('Gastroenterology and Bariatrics Partners', GI),
                           ('Synthetic Surgery Center', GI), ('Lakeside Endoscopy', GI),
                           # the names CPT Studio writes, not every form of them: a written limit of the principle
                           ('Bariatric Surgery Partners', GI), ('Spine Care', VEIN)):
            with self.subTest(name=name):
                self.assertEqual(provision._new_name_problem(name, slug, self.categories[slug]), '')
                self.assertEqual(self.create(name, slug).status_code, 303)
        # another specialty's whole name, alone, stays refused as before
        self.assertEqual(self.create('Orthopedic Surgery', GI).status_code, 409)

    def test_the_console_and_provisioning_read_a_name_alike(self):
        # REPAIR-2, L4 (the re-check): the console read the rule with accents set aside and provisioning with them
        # kept, so 'Véin Clinic' was refused by one and made by the other, and 'Gastroentérology Vein Center' the
        # other way round. One function now applies the rule for both (console.specialty_named).
        vein, bariatrics = 'Vascular surgery (vein)', 'Bariatrics (weight loss)'
        corpus = ((GI, 'Véin Clinic', vein), (GI, 'Gastroentérology Vein Center', ''), (GI, 'VEIN CLINIC', vein),
                  (GI, 'Wéight-Loss Center', bariatrics), (GI, 'Bariatrïcs Partners', bariatrics),
                  (VEIN, 'Vein and Wéight Loss Center', ''),
                  (BARIATRICS, 'GASTROENTEROLOGY Associates', 'Gastroenterology'),
                  (BARIATRICS, 'Weight Loss and Gastroentérology', ''),
                  (ORTHO, 'Orthopédic Surgery and Vein Center', ''), (GI, 'Synthetic Surgery Center', ''),
                  (GI, 'Résumé Health', ''))
        named = re.compile(r"names the (.+) specialty, and this")
        for slug, name, expected in corpus:
            with self.subTest(name=name):
                category = self.categories[slug]
                found = [named.search(problem or '') for problem in (console.workspace_name_problem(name, category),
                                                                     provision._new_name_problem(name, slug, category))]
                self.assertEqual([match.group(1) if match else '' for match in found], [expected, expected])
                self.assertEqual(console.specialty_named(name, slug, category.name), expected)


class SessionTests(r.CustomerCase, TestCase):
    def member_of(self, slug, added=None):
        practice = f.workspace(f'Synthetic {slug} practice', slug=slug)
        if added is not None:
            models.Workspace.objects.filter(pk=practice.pk).update(added_specialties=added)
        return f.member(practice)

    def shell_statements(self, member):
        client = self.client_for(member)
        client.get('/')  # a first load writes whatever the session writes once
        with CaptureQueriesContext(connection) as carried:
            self.assertEqual(client.get('/').status_code, 200)
        with mock.patch.object(customer, 'session_json', return_value=None), \
                CaptureQueriesContext(connection) as bare:
            self.assertEqual(client.get('/').status_code, 200)
        return len(carried.captured_queries), len(bare.captured_queries)

    @override_settings(STORAGES=PLAIN_STATIC)
    def test_the_session_names_every_specialty_with_no_statement_more(self):
        two = self.member_of(VEIN, [BARIATRICS])
        session = self.client_for(two).get('/api/session').json()
        self.assertEqual(session['workspace']['specialty'], TWO)
        shell = self.client_for(two).get('/').content.decode()
        self.assertIn(f'data-specialty="{TWO}"', shell)
        self.assertIn(f'<select id="specialty" disabled><option>{TWO}</option></select>', shell)
        carried, bare = self.shell_statements(two)
        self.assertLessEqual(carried - bare, 3)  # tests/test_r2_viewer.py's rule, for a practice of two
        one = self.member_of(GI)
        self.assertEqual(self.client_for(one).get('/api/session').json()['workspace']['specialty'], 'Gastroenterology')
        one_carried, one_bare = self.shell_statements(one)
        self.assertEqual(carried - bare, one_carried - one_bare)  # the second specialty costs no statement


@override_settings(STORAGES=PLAIN_STATIC)
class ReportTests(r.CustomerCase, TestCase):
    def test_the_report_names_every_specialty(self):
        self.ws = f.workspace('Synthetic vein and weight clinic', slug=VEIN)
        models.Workspace.objects.filter(pk=self.ws.pk).update(added_specialties=[BARIATRICS])
        self.reviewer = f.member(self.ws)
        enc = self.done()
        text = self.report_text(enc, 'draft')
        self.assertIn('Vascular surgery (vein) and Bariatrics', text)


@override_settings(SPECIALTY_CHECK='on', STORAGES=PLAIN_STATIC)
class CardTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.ws = f.workspace('Synthetic digestive care', slug=GI)
        self.reviewer = f.member(self.ws)
        self.console = ops.admin_client(f.user('platform-operator'))
        self.enc = self.started()
        self.use(f.FakeCoder(
            specialty_text=f.succeeded(f.specialty_message('other', other=ORTHO, quote=KNEE, page=2, cite=KNEE)),
            specialty_pages=f.succeeded(f.specialty_message('other', other=ORTHO))))
        self.run_next()

    def page(self):
        response = self.console.get(f'/ops/encounters/{self.enc.pk}')
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_the_console_card_shows_the_quote_only_with_content_opened(self):
        closed = self.page()
        self.assertIn('<h2 id="specialty-title">Specialty check</h2>', closed)
        self.assertIn('<tr><th>Outcome</th><td>Stopped: looks like Orthopedic Surgery.</td></tr>', closed)
        self.assertIn('<tr><th>Checked against</th><td>Gastroenterology</td></tr>', closed)
        self.assertIn('words verified: yes', closed)
        self.assertIn('Shown once the content is open.', closed)
        self.assertNotIn(KNEE, closed)
        opened = self.console.post(f'/ops/encounters/{self.enc.pk}/content',
                                   {'reason': 'practice_check', 'reference': 'Ticket 5521'})
        self.assertEqual(opened.status_code, 303)
        shown = self.page()
        self.assertIn(f'«{KNEE}» (page 2)', shown)
        # the round card's customer sentence never holds the words
        self.assertRegex(shown, r'<th>Customer sentence</th><td>Stopped before coding: this looks like Orthopedic '
                                r'Surgery, but your practice codes Gastroenterology\.')
        self.assertEqual(len(re.findall(re.escape(KNEE), shown)), 3)  # the card, and each read's stored answer
        # who chose, once someone did
        self.client_for(self.reviewer).post(f'/api/encounters/{self.enc.pk}/not-coded',
                                            content_type='application/json')
        chosen = self.page()
        self.assertIn(f"<tr><th>Outcome</th><td>Not coded: {self.reviewer.label()} chose Don&#x27;t code it, ", chosen)

    def test_the_console_says_the_choice_is_made_once_the_practice_chose(self):
        # REPAIR-1, STATES-1: after Don't code it the console still said a person "chooses Code it or Don't code it"
        waiting = self.page()
        self.assertIn("The specialty check stopped this document: a person at the practice chooses Code it or Don't "
                      "code it, and an operator's retry is refused.", waiting)
        self.client_for(self.reviewer).post(f'/api/encounters/{self.enc.pk}/not-coded',
                                            content_type='application/json')
        chosen = self.page()
        self.assertNotIn("chooses Code it or Don't code it", chosen)
        self.assertIn("The practice chose Don't code it for this document: that choice is final, and an operator's "
                      "retry is refused.", chosen)
        self.assertNotIn(f'action="/ops/encounters/{self.enc.pk}/retry"', chosen)

    def test_the_runs_are_labelled_and_costed(self):
        page = self.page()
        self.assertIn("<h3>The check's runs</h3>", page)
        for label in (fs.RUN_LABELS[fs.TEXT], fs.RUN_LABELS[fs.PAGES]):
            with self.subTest(label=label):
                self.assertIn(f'<strong>{label}</strong>', page)
        runs = models.ProviderRun.objects.filter(encounter=self.enc, purpose__in=fs.PURPOSES)
        self.assertEqual(runs.count(), 2)
        for run in runs:
            self.assertIn(f'<td class="mono">{run.request_sha256}</td>', page)
        self.assertNotIn(fs.RUN_LABELS[fs.REFEREE], page)
        # the Spending page counts the check's runs as CPT Studio's AI cost
        spending = console.spending()
        self.assertEqual(spending['total']['runs'], 2)
        self.assertEqual(spending['other_runs'], 0)


@override_settings(STORAGES=PLAIN_STATIC, SPECIALTY_CHECK='on')
class AnesthesiaStandsAloneTests(r.CustomerCase, TestCase):
    """Ruling R2 (the owner's D960): an anesthesia practice is never mixed with another specialty. The console's act
    refuses anesthesia added to another practice, and any specialty added to an anesthesia practice, writing nothing and
    auditing nothing; the card offers neither; a column that would mix them is read as not added, so no page names a
    mixed practice and the check is never asked about one - and such an entry, written by another release, is
    cleared by its REMOVE, every write normalizing the column (S1's refutation, SM-1); and a practice of several other
    specialties - vein and bariatrics - adds and removes as before. The anesthesia category is made as provisioning
    makes it."""

    def setUp(self):
        super().setUp()
        self.vein = f.workspace('Synthetic vein clinic', slug=VEIN)
        self.anesthesia = anesthesia_workspace()
        self.console = ops.admin_client(f.user('platform-operator'))

    def act(self, practice, act, slug):
        return self.console.post(f'/ops/workspaces/{practice.pk}/specialties',
                                 {'act': act, 'specialty': slug, 'requested_by': 'Synthetic practice contact, ticket 5120'})

    @staticmethod
    def added(practice):
        return models.Workspace.objects.get(pk=practice.pk).added_specialties

    def card(self, practice) -> str:
        """The workspace page's Specialties card, as the console renders it."""
        page = self.console.get(f'/ops/workspaces/{practice.pk}').content.decode()
        start = page.index('aria-labelledby="specialties-title"')
        return page[start:page.index('</section>', start)]

    @staticmethod
    def loaded(practice):
        return models.Workspace.objects.select_related('category').get(pk=practice.pk)

    def test_anesthesia_is_never_added_to_another_practice(self):
        gi = f.workspace('Synthetic digestive care', slug=GI)
        eyes = f.workspace('Synthetic eye care', slug=EYES)  # the S6 merge of main: an eye practice too
        for practice in (self.vein, gi, eyes):
            with self.subTest(practice=practice.name):
                refused = self.act(practice, 'add', ANESTHESIA)
                self.assertEqual(refused.status_code, 409)
                self.assertIn(specialty.ANESTHESIA_OWN_PRACTICE, refused.content.decode())
                self.assertIsNone(self.added(practice))
                self.assertNotIn(f'<option value="{ANESTHESIA}">', self.card(practice))  # never offered
        # a practice of two other specialties is refused it too, and keeps its two
        models.Workspace.objects.filter(pk=self.vein.pk).update(added_specialties=[BARIATRICS])
        self.assertEqual(self.act(self.vein, 'add', ANESTHESIA).status_code, 409)
        self.assertEqual(self.added(self.vein), [BARIATRICS])
        with self.assertRaises(specialty.ChangeRefused) as caught:
            specialty.change(self.loaded(gi), specialty.ADD, ANESTHESIA)
        self.assertEqual((caught.exception.message, caught.exception.status), (specialty.ANESTHESIA_OWN_PRACTICE, 409))
        self.assertFalse(models.AuditEvent.objects.filter(event__startswith='operator.specialty').exists())

    def test_no_specialty_is_added_to_an_anesthesia_practice(self):
        for slug in (GI, NEURO, ORTHO, VEIN, BARIATRICS, EYES):  # the S6 merge of main: eyes refused too
            with self.subTest(slug=slug):
                refused = self.act(self.anesthesia, 'add', slug)
                self.assertEqual(refused.status_code, 409)
                self.assertIn(specialty.ANESTHESIA_ALONE, refused.content.decode())
                with self.assertRaises(specialty.ChangeRefused) as caught:
                    specialty.change(self.loaded(self.anesthesia), specialty.ADD, slug)
                self.assertEqual((caught.exception.message, caught.exception.status),
                                 (specialty.ANESTHESIA_ALONE, 409))
        self.assertIsNone(self.added(self.anesthesia))
        # its own slug is the one it already codes, as before
        self.assertIn('This practice already codes Anesthesia.',
                      self.act(self.anesthesia, 'add', ANESTHESIA).content.decode())
        self.assertFalse(models.AuditEvent.objects.filter(event__startswith='operator.specialty').exists())
        # the card offers nothing to add: no form, no choice
        card = self.card(self.anesthesia)
        self.assertIn('<li>Anesthesia (first specialty: it stays)</li>', card)
        self.assertNotIn('<form', card)
        self.assertNotIn('<option', card)

    def test_the_card_offers_neither_from_the_row_as_loaded(self):
        vein, anesthesia = self.loaded(self.vein), self.loaded(self.anesthesia)
        with self.assertNumQueries(0):
            cards = (specialty.workspace_card(vein), specialty.workspace_card(anesthesia))
        # main's D1120 made Ophthalmology (eyes) addable to another practice (the S6 merge; amended on purpose):
        # anesthesia still is not
        self.assertEqual([slug for slug, _name in cards[0]['addable']], [GI, NEURO, ORTHO, BARIATRICS, EYES])
        self.assertEqual(cards[1]['addable'], [])

    def test_a_column_that_would_mix_them_is_read_as_not_added(self):
        # change() never writes one; a column written by any other means is read as R2 allows, at no statement
        vein, anesthesia = self.loaded(self.vein), self.loaded(self.anesthesia)
        vein.added_specialties = [ANESTHESIA, BARIATRICS, ANESTHESIA]
        anesthesia.added_specialties = [GI, BARIATRICS]
        with self.assertNumQueries(0):
            self.assertEqual((specialty.held(vein), specialty.label(vein)), ([VEIN, BARIATRICS], TWO))
            self.assertEqual(specialty.practice(vein), [(VEIN, 'Vascular surgery (vein)'),
                                                        (BARIATRICS, 'Bariatrics (weight loss)')])
            self.assertEqual((specialty.held(anesthesia), specialty.label(anesthesia), specialty.practice(anesthesia)),
                             ([ANESTHESIA], 'Anesthesia', [(ANESTHESIA, 'Anesthesia')]))
            self.assertNotIn(ANESTHESIA, [slug for slug, _name in specialty.workspace_card(vein)['added']])
            self.assertEqual(specialty.workspace_card(anesthesia)['added'], [])

    def test_a_mixed_entry_another_release_wrote_is_cleared_by_its_remove_and_any_write_normalizes(self):
        # S1's refutation, SM-1: an earlier release's console, which knows no R2, adds a specialty to an anesthesia
        # practice. _added hides the entry, and its REMOVE was refused as a specialty the practice does not code, so it
        # stayed for good. Its REMOVE succeeds now, by its slug, and writes the list as _added reads it
        models.Workspace.objects.filter(pk=self.anesthesia.pk).update(added_specialties=[GI, BARIATRICS])
        self.assertEqual(specialty.workspace_card(self.loaded(self.anesthesia))['added'], [])
        self.assertEqual(self.act(self.anesthesia, 'remove', GI).status_code, 303)
        self.assertIsNone(self.added(self.anesthesia))  # the other hidden entry goes with the same write
        removed = models.AuditEvent.objects.filter(event='operator.specialty_removed')
        self.assertEqual([event.data['category'] for event in removed], [GI])
        # anesthesia hidden in another practice's column: the same
        gi = f.workspace('Synthetic digestive care', slug=GI)
        models.Workspace.objects.filter(pk=gi.pk).update(added_specialties=[ANESTHESIA])
        self.assertEqual(specialty.change(self.loaded(gi), specialty.REMOVE, ANESTHESIA), [])
        self.assertIsNone(self.added(gi))
        # a specialty neither added nor written is refused as before, and nothing is written
        models.Workspace.objects.filter(pk=gi.pk).update(added_specialties=[VEIN])
        with self.assertRaises(specialty.ChangeRefused) as caught:
            specialty.change(self.loaded(gi), specialty.REMOVE, NEURO)
        self.assertEqual(caught.exception.message, specialty.DOES_NOT_CODE.format(name='Neurosurgery'))
        self.assertEqual(self.added(gi), [VEIN])
        # any successful write normalizes the column: what _added reads, with the act applied - an add as a remove
        models.Workspace.objects.filter(pk=self.vein.pk).update(
            added_specialties=[BARIATRICS, BARIATRICS, 'synthetic-coding', 7, VEIN, ANESTHESIA])
        self.assertEqual(specialty.change(self.loaded(self.vein), specialty.ADD, GI), [BARIATRICS, GI])
        self.assertEqual(self.added(self.vein), [BARIATRICS, GI])
        # and a closed practice keeps its column: nothing changes there, an entry hidden or not (CLOSED_PRACTICE)
        models.Workspace.objects.filter(pk=self.anesthesia.pk).update(added_specialties=[NEURO],
                                                                      closed_at=timezone.now())
        with self.assertRaises(specialty.ChangeRefused) as caught:
            specialty.change(self.loaded(self.anesthesia), specialty.REMOVE, NEURO)
        self.assertEqual(caught.exception.message, specialty.CLOSED_PRACTICE)
        self.assertEqual(self.added(self.anesthesia), [NEURO])

    def test_a_practice_of_several_other_specialties_adds_and_removes_as_before(self):
        models.Workspace.objects.filter(pk=self.vein.pk).update(added_specialties=[BARIATRICS])
        self.assertEqual(self.act(self.vein, 'add', GI).status_code, 303)
        self.assertEqual(self.added(self.vein), [BARIATRICS, GI])
        card = self.card(self.vein)
        for slug in (NEURO, ORTHO):
            self.assertIn(f'<option value="{slug}">', card)
        self.assertNotIn(f'<option value="{ANESTHESIA}">', card)
        self.assertEqual(self.act(self.vein, 'remove', BARIATRICS).status_code, 303)
        self.assertEqual(self.added(self.vein), [GI])
        self.assertEqual(self.act(self.vein, 'remove', GI).status_code, 303)
        self.assertIsNone(self.added(self.vein))
        self.assertEqual(models.AuditEvent.objects.filter(event__startswith='operator.specialty').count(), 3)
