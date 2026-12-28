"""Owner direction 2026-11-22 (D390): Neurosurgery and Orthopedic Surgery beside Gastroenterology, the GI way. The
specialty is the member's workspace category, a label the page and the PDF report show; nothing codes from it (D358).
These pin that the page names the member's own specialty where it used to say Gastroenterology or GI."""
import json
import pathlib

from django.conf import settings
from django.test import Client, TestCase, override_settings

from studio import client_contract, models, state
from tests.support import rounds as r
from tests.test_physician_report import flat, text_of

PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
APP_JS = pathlib.Path(__file__).resolve().parent.parent / 'studio' / 'static' / 'studio' / 'app.js'


def specialty_member(slug, name):
    category, _ = models.Category.objects.get_or_create(slug=slug, defaults={'name': name, 'profiles_version': 'fable-coding@1'})
    workspace = models.Workspace.objects.create(name=name, category=category)
    user = models.User.objects.create_user(username=f'owner-{slug}', password='synthetic-pass-123!', display_name=name)
    models.Membership.objects.create(user=user, workspace=workspace, role=models.Membership.OWNER)
    return user, workspace


@override_settings(STORAGES=PLAIN_STATIC)
class PageNamesTheMembersSpecialtyTests(TestCase):
    def page(self, user):
        client = Client()
        client.force_login(user)
        response = client.get('/')
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_each_specialty_sees_its_own_name_and_never_gastroenterology(self):
        for slug, name in (('neurosurgery', 'Neurosurgery'), ('orthopedic-surgery', 'Orthopedic Surgery')):
            with self.subTest(specialty=name):
                user, _ = specialty_member(slug, name)
                html = self.page(user)
                self.assertIn(f'<select id="specialty" disabled><option>{name}</option></select>', html)
                self.assertIn(f'data-specialty="{name}"', html)
                self.assertNotIn('Gastroenterology', html)
        user, _ = specialty_member('gastroenterology', 'Gastroenterology')
        html = self.page(user)
        self.assertIn('<select id="specialty" disabled><option>Gastroenterology</option></select>', html)

    def test_the_page_script_holds_no_specialty_of_its_own(self):
        source = APP_JS.read_text(encoding='utf-8')
        for fixed in ('GASTROENTEROLOGY', 'Gastroenterology', 'synthetic GI document'):
            self.assertNotIn(fixed, source)
        # the session's specialty first (it follows the signed-in workspace, refutation N1-3-1), the shell's before it
        self.assertIn('text(state.session?.workspace?.specialty) || shell', source)
        self.assertIn("const specialty = text(session.workspace?.specialty);", source)
        # the Specialty field and a drawn review heading follow each session read (N2-2-5), and the session is read
        # again when the upload dialog or a document opens (N2-2-2)
        self.assertIn('  if (specialty && specialtyOption) specialtyOption.textContent = specialty;\n', source)
        self.assertIn('  if (eyebrow) eyebrow.textContent = specialtyEyebrow();\n', source)
        self.assertIn('  loadSession();\n  return openDialog(\'uploadDialog\');\n', source)
        self.assertIn("    loadSession();  // the review heading's specialty follows the session", source)

    def test_the_session_names_the_workspace_specialty(self):
        for slug, name in (('neurosurgery', 'Neurosurgery'), ('orthopedic-surgery', 'Orthopedic Surgery')):
            with self.subTest(specialty=name):
                user, workspace = specialty_member(slug, name)
                client = Client()
                client.force_login(user)
                session = client.get('/api/session', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION).json()
                self.assertEqual(session['workspace'], {'id': str(workspace.pk), 'name': name, 'specialty': name,
                                                        'time_zone': 'America/Los_Angeles'})


class ReportNamesTheWorkspaceSpecialtyTests(r.CustomerCase, TestCase):
    def test_the_pdf_report_prints_the_workspace_specialty(self):
        category, _ = models.Category.objects.get_or_create(
            slug='orthopedic-surgery', defaults={'name': 'Orthopedic Surgery', 'profiles_version': 'fable-coding@1'})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=category)
        enc = self.encounter()
        r.write_round(enc, codes=[r.row('27447', 'ready')])
        client = self.client_for(self.reviewer)
        made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')
        self.assertEqual(made.status_code, 201, made.content)
        text = flat(text_of(client.get(made.json()['download_url']).content))
        self.assertIn('Orthopedic Surgery', text)
        self.assertNotIn('Gastroenterology', text)


# Owner direction 2026-12-03 (D558): Vascular surgery (vein) and Bariatrics (weight loss), added like the others. Their
# names are provisioning's own (provision.SPECIALTIES), so these read what an installed practice is shown.
NEW_SPECIALTIES = ('vascular-surgery-vein', 'bariatrics-weight-loss')


def specialty_name(slug):
    from studio.management.commands import provision
    return provision.SPECIALTIES[slug][0]


@override_settings(STORAGES=PLAIN_STATIC)
class NewSpecialtiesAreShownAsTheOthersTests(TestCase):
    """The page, the session and the console name each new specialty where they name the others."""

    def test_the_names_are_the_ones_the_owner_was_offered(self):
        self.assertEqual([specialty_name(slug) for slug in NEW_SPECIALTIES],
                         ['Vascular surgery (vein)', 'Bariatrics (weight loss)'])

    def test_each_new_specialty_sees_its_own_name_on_its_page_and_no_other_specialtys(self):
        from studio.management.commands import provision
        everyone = [name for name, _ in provision.SPECIALTIES.values()]
        for slug in NEW_SPECIALTIES:
            name = specialty_name(slug)
            with self.subTest(specialty=name):
                user, _ = specialty_member(slug, name)
                client = Client()
                client.force_login(user)
                response = client.get('/')
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertIn(f'<select id="specialty" disabled><option>{name}</option></select>', html)
                self.assertIn(f'data-specialty="{name}"', html)
                for other in everyone:
                    if other != name:
                        self.assertNotIn(other, html)

    def test_the_session_names_each_new_specialty(self):
        for slug in NEW_SPECIALTIES:
            name = specialty_name(slug)
            with self.subTest(specialty=name):
                user, workspace = specialty_member(slug, name)
                client = Client()
                client.force_login(user)
                session = client.get('/api/session', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION).json()
                self.assertEqual(session['workspace'], {'id': str(workspace.pk), 'name': name, 'specialty': name,
                                                        'time_zone': 'America/Los_Angeles'})

    def test_the_console_lists_each_new_specialty_and_creates_its_workspaces(self):
        from tests.support import operator as ops
        gi_owner, gi = specialty_member('gastroenterology', 'Gastroenterology')
        made = {slug: specialty_member(slug, specialty_name(slug)) for slug in NEW_SPECIALTIES}
        console = ops.admin_client(models.User.objects.create_user(username='platform-operator',
                                                                   password='synthetic-pass-123!'))
        listed = console.get('/ops/workspaces').content.decode()
        for slug, (user, workspace) in made.items():
            name = specialty_name(slug)
            with self.subTest(specialty=name):
                self.assertIn(f'<td><a href="/ops/workspaces/{workspace.pk}">{name}</a></td><td>{name}</td>', listed)
                self.assertIn(f'<option value="{workspace.category.pk}">{name}</option>', listed)  # the create form
                detail = console.get(f'/ops/workspaces/{workspace.pk}').content.decode()
                self.assertIn(f'<p class="lead">{name} · ', detail)
                people = console.get('/ops/people').content.decode()
                self.assertIn(f'<span class="muted">{name}</span>', people)
                self.assertIn(f'<option value="{workspace.pk}">{name} · {name}</option>', people)  # the add form
        vein = made['vascular-surgery-vein'][1].category
        answer = console.post('/ops/workspaces/new', {'name': 'Lakeshore Vein Clinic', 'category': str(vein.pk),
                                                      'requested_by': 'Synthetic practice contact, ticket 2207'})
        self.assertEqual(answer.status_code, 303)
        self.assertEqual(models.Workspace.objects.get(name='Lakeshore Vein Clinic').category, vein)
        # a new workspace's name names no other specialty, the new ones included
        before = models.Workspace.objects.count()
        for name in ('Vascular Surgery Vein', 'bariatrics-weight-loss'):
            with self.subTest(name=name):
                refused = console.post('/ops/workspaces/new', {
                    'name': name, 'category': str(gi.category.pk),
                    'requested_by': 'Synthetic practice contact, ticket 2208'})
                self.assertEqual(refused.status_code, 409)
        self.assertEqual(models.Workspace.objects.count(), before)


class ReportNamesEachNewSpecialtyTests(r.CustomerCase, TestCase):
    def test_the_pdf_report_prints_each_new_specialty(self):
        from studio.management.commands import provision
        for slug in NEW_SPECIALTIES:
            name, profiles_version = provision.SPECIALTIES[slug]
            with self.subTest(specialty=name):
                category, _ = models.Category.objects.get_or_create(
                    slug=slug, defaults={'name': name, 'profiles_version': profiles_version})
                models.Workspace.objects.filter(pk=self.ws.pk).update(category=category)
                enc = self.encounter()
                r.write_round(enc, codes=[r.row('36475', 'ready')])
                client = self.client_for(self.reviewer)
                made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                    {'kind': 'draft', 'fmt': 'pdf', 'round': state.latest_round(enc).number}),
                    content_type='application/json')
                self.assertEqual(made.status_code, 201, made.content)
                text = flat(text_of(client.get(made.json()['download_url']).content))
                self.assertIn(name, text)
                self.assertNotIn('Gastroenterology', text)


class NewPracticesPeopleStayInTheirPracticeTests(r.CustomerCase, TestCase):
    """D558's practices as the installer provisions them (manage.py provision, an owner and a review agent each): each
    account lists and opens its own practice's documents alone, and answers 404 for another practice's - the GI test
    practice's, the other new practice's - as every practice's people do (studio.customer, active_membership)."""

    def provision(self, slug, owner, agent):
        import io
        import tempfile
        from pathlib import Path

        from django.core.management import call_command
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in (owner, agent):
            (Path(folder.name) / name).write_text(f'{name}-Synthetic-Pass-0rd-7351\n', encoding='utf-8')
        call_command('provision', '--specialty', slug, '--owner-username', owner, '--owner-password-file',
                     str(Path(folder.name) / owner), '--agent-username', agent, '--agent-password-file',
                     str(Path(folder.name) / agent), stdout=io.StringIO())
        return models.Workspace.objects.get(category__slug=slug)

    def test_each_new_practices_people_see_their_own_documents_alone(self):
        own = {self.reviewer: self.encounter()}  # the GI test practice's reviewer and document
        for slug, owner, agent in (('vascular-surgery-vein', 'owner-vein', 'review-agent-vein'),
                                   ('bariatrics-weight-loss', 'owner-bariatrics', 'review-agent-bariatrics')):
            workspace = self.provision(slug, owner, agent)
            by = models.User.objects.get(username=owner)
            enc = r.f.encounter(workspace, by, service_date='2026-11-09', insurance='commercial',
                                title=f'Synthetic {slug} note')
            r.f.upload(enc, by)
            for username in (owner, agent):
                own[models.User.objects.get(username=username)] = enc
        documents = set(own.values())
        self.assertEqual(len(documents), 3)
        for user, mine in own.items():
            with self.subTest(user=user.username):
                client = self.client_for(user)
                header = {'HTTP_X_CPT_STUDIO_CLIENT': client_contract.VERSION}
                listed = client.get('/api/encounters', **header).json()['encounters']
                self.assertEqual([row['id'] for row in listed], [str(mine.pk)])
                self.assertEqual(client.get(f'/api/encounters/{mine.pk}', **header).status_code, 200)
                for other in documents - {mine}:
                    self.assertEqual(client.get(f'/api/encounters/{other.pk}', **header).status_code, 404)
                    self.assertEqual(client.get(f'/api/encounters/{other.pk}/original').status_code, 404)
                session = client.get('/api/session', **header).json()
                self.assertEqual(session['workspace']['id'], str(mine.workspace_id))


# Owner direction 2026-12-18 (D1120): Ophthalmology (eyes), added as D558 added the two before it. Its name is
# provisioning's own (provision.SPECIALTIES), so these read what an installed practice is shown.
EYES = 'ophthalmology-eyes'


@override_settings(STORAGES=PLAIN_STATIC)
class OphthalmologyIsShownAsTheOthersTests(TestCase):
    """The page, the session and the console name Ophthalmology (eyes) where they name the others."""

    def test_the_name_is_the_one_the_owner_was_offered(self):
        self.assertEqual(specialty_name(EYES), 'Ophthalmology (eyes)')

    def test_an_eye_practice_sees_its_own_name_on_its_page_and_no_other_specialtys(self):
        from studio.management.commands import provision
        name = specialty_name(EYES)
        user, _ = specialty_member(EYES, name)
        client = Client()
        client.force_login(user)
        response = client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn(f'<select id="specialty" disabled><option>{name}</option></select>', html)
        self.assertIn(f'data-specialty="{name}"', html)
        for other, _ in provision.SPECIALTIES.values():
            if other != name:
                self.assertNotIn(other, html)

    def test_the_session_names_it(self):
        name = specialty_name(EYES)
        user, workspace = specialty_member(EYES, name)
        client = Client()
        client.force_login(user)
        session = client.get('/api/session', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION).json()
        self.assertEqual(session['workspace'], {'id': str(workspace.pk), 'name': name, 'specialty': name,
                                                'time_zone': 'America/Los_Angeles'})

    def test_the_console_lists_it_creates_its_workspaces_and_offers_it_to_another_practice(self):
        from tests.support import operator as ops
        name = specialty_name(EYES)
        _gi_owner, gi = specialty_member('gastroenterology', 'Gastroenterology')
        _owner, workspace = specialty_member(EYES, name)
        console = ops.admin_client(models.User.objects.create_user(username='platform-operator',
                                                                   password='synthetic-pass-123!'))
        listed = console.get('/ops/workspaces').content.decode()
        self.assertIn(f'<td><a href="/ops/workspaces/{workspace.pk}">{name}</a></td><td>{name}</td>', listed)
        self.assertIn(f'<option value="{workspace.category.pk}">{name}</option>', listed)  # the create form
        detail = console.get(f'/ops/workspaces/{workspace.pk}').content.decode()
        self.assertIn(f'<p class="lead">{name} · ', detail)
        people = console.get('/ops/people').content.decode()
        self.assertIn(f'<span class="muted">{name}</span>', people)
        self.assertIn(f'<option value="{workspace.pk}">{name} · {name}</option>', people)  # the add form
        # another practice's Specialties card offers it (D572: CPT Studio's specialties, studio.fable.specialty)
        other = console.get(f'/ops/workspaces/{gi.pk}').content.decode()
        self.assertIn(f'<option value="{EYES}">{name}</option>', other)
        answer = console.post('/ops/workspaces/new', {'name': 'Lakeshore Eye Center',
                                                      'category': str(workspace.category.pk),
                                                      'requested_by': 'Synthetic practice contact, ticket 3107'})
        self.assertEqual(answer.status_code, 303)
        self.assertEqual(models.Workspace.objects.get(name='Lakeshore Eye Center').category, workspace.category)
        # a new workspace's name names no other specialty, this one included
        before = models.Workspace.objects.count()
        for refused_name in ('Ophthalmology Eyes', 'ophthalmology-eyes', 'Eyes', 'North Shore Ophthalmology'):
            with self.subTest(name=refused_name):
                refused = console.post('/ops/workspaces/new', {
                    'name': refused_name, 'category': str(gi.category.pk),
                    'requested_by': 'Synthetic practice contact, ticket 3108'})
                self.assertEqual(refused.status_code, 409)
        self.assertEqual(models.Workspace.objects.count(), before)


class ReportNamesOphthalmologyTests(r.CustomerCase, TestCase):
    def test_the_pdf_report_prints_ophthalmology(self):
        from studio.management.commands import provision
        name, profiles_version = provision.SPECIALTIES[EYES]
        category, _ = models.Category.objects.get_or_create(
            slug=EYES, defaults={'name': name, 'profiles_version': profiles_version})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=category)
        enc = self.encounter()
        r.write_round(enc, codes=[r.row('66984', 'ready')])
        client = self.client_for(self.reviewer)
        made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')
        self.assertEqual(made.status_code, 201, made.content)
        text = flat(text_of(client.get(made.json()['download_url']).content))
        self.assertIn(name, text)
        self.assertNotIn('Gastroenterology', text)


class OphthalmologyPeopleStayInTheirPracticeTests(r.CustomerCase, TestCase):
    """D1120's practice as the installer provisions it (manage.py provision, owner-eyes and review-agent-eyes): each
    account lists and opens its own practice's documents alone, and answers 404 for another practice's - the GI test
    practice's and a vein practice's - as every practice's people do (studio.customer, active_membership)."""

    def provision(self, slug, owner, agent):
        import io
        import tempfile
        from pathlib import Path

        from django.core.management import call_command
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in (owner, agent):
            (Path(folder.name) / name).write_text(f'{name}-Synthetic-Pass-0rd-7351\n', encoding='utf-8')
        call_command('provision', '--specialty', slug, '--owner-username', owner, '--owner-password-file',
                     str(Path(folder.name) / owner), '--agent-username', agent, '--agent-password-file',
                     str(Path(folder.name) / agent), stdout=io.StringIO())
        return models.Workspace.objects.get(category__slug=slug)

    def test_the_eye_practices_people_see_their_own_documents_alone(self):
        own = {self.reviewer: self.encounter()}  # the GI test practice's reviewer and document
        for slug, owner, agent in (('vascular-surgery-vein', 'owner-vein', 'review-agent-vein'),
                                   (EYES, 'owner-eyes', 'review-agent-eyes')):
            workspace = self.provision(slug, owner, agent)
            by = models.User.objects.get(username=owner)
            enc = r.f.encounter(workspace, by, service_date='2026-11-09', insurance='commercial',
                                title=f'Synthetic {slug} note')
            r.f.upload(enc, by)
            for username in (owner, agent):
                own[models.User.objects.get(username=username)] = enc
        documents = set(own.values())
        self.assertEqual(len(documents), 3)
        for user, mine in own.items():
            with self.subTest(user=user.username):
                client = self.client_for(user)
                header = {'HTTP_X_CPT_STUDIO_CLIENT': client_contract.VERSION}
                listed = client.get('/api/encounters', **header).json()['encounters']
                self.assertEqual([row['id'] for row in listed], [str(mine.pk)])
                self.assertEqual(client.get(f'/api/encounters/{mine.pk}', **header).status_code, 200)
                for other in documents - {mine}:
                    self.assertEqual(client.get(f'/api/encounters/{other.pk}', **header).status_code, 404)
                    self.assertEqual(client.get(f'/api/encounters/{other.pk}/original').status_code, 404)
                session = client.get('/api/session', **header).json()
                self.assertEqual(session['workspace']['id'], str(mine.workspace_id))
