"""D572 (the build specification 8.7, 3.2, 3.3 and 5.6): a practice of several specialties, as the console makes it and
every page names it. The console's act adds or removes a specialty - a recent second factor, who asked, provisioning's
lock, an audit row naming the slug - and refuses an unknown slug, a closed practice, one it already codes, its first,
and one it does not code, writing nothing; its card and the workspaces list name every specialty. The label joins one,
two and three names; the session names them all at no statement more (the shell's gate) and reads exactly as before for
a practice of one; the report prints them; the console's Specialty check card shows the document's words only with the
content open, and the check's runs labelled and costed. Synthetic data only."""
import re
import time
from unittest import mock

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from studio import console, customer, models, request_meta, specialty
from studio.fable import specialty as fs
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r

PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
GI, ORTHO, VEIN, BARIATRICS = f.GI, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS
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
