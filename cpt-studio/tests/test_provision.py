"""manage.py provision: the owner, the review agent and a human reviewer (owner decision 2026-10-28, a doctor's
demonstration account). Passwords come from files and are never printed."""
import ast
import io
import os
import tempfile
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.conf import settings
from django.test import TestCase

from studio import models, operator

OWNER_PASSWORD = 'owner-Pass-0rd-for-tests-9184'
AGENT_PASSWORD = 'agent-Pass-0rd-for-tests-7731'
REVIEWER_PASSWORD = 'reviewer-Pass-0rd-for-tests-5520'


class ProvisionTests(TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def secret(self, name, value):
        path = Path(self.dir.name) / name
        path.write_text(value + '\n', encoding='utf-8')
        return str(path)

    def run_command(self, *args):
        out = io.StringIO()
        call_command('provision', *args, stdout=out)
        return out.getvalue()

    def provision_owner_and_agent(self):
        return self.run_command('--owner-username', 'owner1', '--owner-password-file', self.secret('o', OWNER_PASSWORD),
                                '--agent-username', 'agent1', '--agent-password-file', self.secret('a', AGENT_PASSWORD))

    def test_owner_and_agent_as_before(self):
        out = self.provision_owner_and_agent()
        self.assertIn('created human account owner1 (owner)', out)
        self.assertIn('created agent account agent1 (reviewer)', out)
        self.assertTrue(models.User.objects.get(username='owner1').check_password(OWNER_PASSWORD))
        self.assertIsNone(models.Workspace.objects.get().time_zone, 'nobody chose one')

    def test_a_human_reviewer_is_added_to_the_existing_workspace_without_owner_arguments(self):
        self.provision_owner_and_agent()
        owner_hash = models.User.objects.get(username='owner1').password
        out = self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-display-name', 'Demo reviewer',
                               '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD))
        self.assertIn('created human account demo-reviewer (reviewer)', out)
        self.assertNotIn(REVIEWER_PASSWORD, out)
        user = models.User.objects.get(username='demo-reviewer')
        self.assertEqual(user.actor_kind, models.User.HUMAN)
        self.assertEqual(user.display_name, 'Demo reviewer')
        self.assertTrue(user.check_password(REVIEWER_PASSWORD))
        membership = models.Membership.objects.get(user=user)
        self.assertEqual(membership.role, models.Membership.REVIEWER)
        self.assertTrue(membership.active)
        self.assertEqual(models.Workspace.objects.count(), 1)
        self.assertEqual(models.User.objects.get(username='owner1').password, owner_hash)
        events = models.AuditEvent.objects.filter(event='account.provisioned', data__username='demo-reviewer')
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.get().data['role'], models.Membership.REVIEWER)

    def test_a_second_run_keeps_the_reviewer_and_its_password(self):
        self.provision_owner_and_agent()
        self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD))
        out = self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-password-file', self.secret('r2', 'another-Pass-0rd-3311'))
        self.assertIn('kept human account demo-reviewer (reviewer)', out)
        self.assertTrue(models.User.objects.get(username='demo-reviewer').check_password(REVIEWER_PASSWORD))
        self.assertEqual(models.User.objects.filter(username='demo-reviewer').count(), 1)

    def test_a_reviewer_needs_an_existing_workspace(self):
        with self.assertRaisesMessage(CommandError, 'provision it with its owner first'):
            self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD))
        self.assertFalse(models.User.objects.filter(username='demo-reviewer').exists())
        self.assertFalse(models.Workspace.objects.exists())

    def test_a_reviewer_needs_a_password_file_and_an_empty_one_is_refused(self):
        self.provision_owner_and_agent()
        with self.assertRaisesMessage(CommandError, '--reviewer-password-file is required'):
            self.run_command('--reviewer-username', 'demo-reviewer')
        with self.assertRaisesMessage(CommandError, 'Password file is empty'):
            self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-password-file', self.secret('e', ''))
        self.assertFalse(models.User.objects.filter(username='demo-reviewer').exists())

    def test_nothing_to_provision_is_refused(self):
        with self.assertRaisesMessage(CommandError, '--owner-username is required'):
            self.run_command()

    def test_an_owner_is_never_demoted_and_an_agent_never_becomes_human(self):
        self.provision_owner_and_agent()
        with self.assertRaisesMessage(CommandError, 'never demotes an owner'):
            self.run_command('--reviewer-username', 'owner1', '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD))
        self.assertEqual(models.Membership.objects.get(user__username='owner1').role, models.Membership.OWNER)
        with self.assertRaisesMessage(CommandError, 'different actor kind'):
            self.run_command('--reviewer-username', 'agent1', '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD))
        self.assertEqual(models.User.objects.get(username='agent1').actor_kind, models.User.AGENT)


class OperatorAccountTests(TestCase):
    """Release 1, the installer lens: provisioning refuses an operator's account in every role before it reads or
    writes anything, and so never makes an operator a member of a practice or sets, or lets anything write, an
    operator's password. An operator's account is one named in the installer's operator accounts (whether or not it
    exists yet) or one that holds an operator grant."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.password = self.secret('p', OWNER_PASSWORD)

    def secret(self, name, value):
        path = Path(self.dir.name) / name
        path.write_text(value + '\n', encoding='utf-8')
        return str(path)

    def state(self):
        return (models.User.objects.count(), models.Membership.objects.count(), models.Workspace.objects.count(),
                models.AuditEvent.objects.count(), list(models.User.objects.order_by('pk').values_list('password', flat=True)))

    def refused(self, *args):
        out = io.StringIO()
        with self.assertRaises(CommandError) as raised:
            call_command('provision', *args, stdout=out)
        message = str(raised.exception)
        self.assertIn('operator account', message)
        self.assertIn('nothing was changed', message)
        for text in (message, out.getvalue()):  # no password is ever written, refused or not
            self.assertNotIn(OWNER_PASSWORD, text)
        return message

    def operator_account(self, username, kind=models.User.HUMAN):
        user = models.User.objects.create(username=username, actor_kind=kind, display_name=username)
        user.set_password('synthetic-operator-Pass-0rd-4471')
        user.save()
        if kind == models.User.HUMAN:
            operator.grant(user, 'Synthetic test grant: an operator account for the provisioning refusal.', 'tests')
        return user

    def test_the_installers_operator_is_never_made_an_owner_and_its_password_is_never_set(self):
        user = self.operator_account('platform-operator')
        before = self.state()
        message = self.refused('--owner-username', 'platform-operator', '--owner-password-file', self.password,
                               '--reset-passwords')
        self.assertIn("installer's operator accounts", message)
        self.assertEqual(self.state(), before)  # no workspace, membership, audit row or password change
        user.refresh_from_db()
        self.assertTrue(user.check_password('synthetic-operator-Pass-0rd-4471'))
        self.assertFalse(models.Membership.objects.filter(user=user).exists())

    def test_the_installers_operator_names_are_refused_before_the_accounts_exist_and_in_every_role(self):
        before = self.state()
        for args in (('--owner-username', 'platform-operator', '--owner-password-file', self.password),
                     ('--owner-username', 'Platform-Operator ', '--owner-password-file', self.password),
                     ('--owner-username', 'owner1', '--owner-password-file', self.password,
                      '--agent-username', 'ops-agent', '--agent-password-file', self.password),
                     ('--owner-username', 'owner1', '--owner-password-file', self.password,
                      '--reviewer-username', 'platform-operator', '--reviewer-password-file', self.password)):
            with self.subTest(args=args):
                self.refused(*args)
        self.assertEqual(self.state(), before)  # neither account was created, nor owner1, nor any workspace

    def test_any_account_holding_an_operator_grant_is_refused_in_every_role(self):
        self.operator_account('dr-ops')
        before = self.state()
        for args in (('--owner-username', 'dr-ops', '--owner-password-file', self.password, '--reset-passwords'),
                     ('--owner-username', 'owner1', '--owner-password-file', self.password,
                      '--reviewer-username', 'dr-ops', '--reviewer-password-file', self.password)):
            with self.subTest(args=args):
                self.assertIn('holds an operator grant', self.refused(*args))
        self.assertEqual(self.state(), before)

    def test_an_account_whose_grant_was_revoked_is_no_operator_here(self):
        user = self.operator_account('former-ops')
        operator.revoke(user, 'Synthetic test: revoked before provisioning.', 'Synthetic Admin')
        call_command('provision', '--owner-username', 'former-ops', '--owner-password-file', self.password,
                     '--reset-passwords', stdout=io.StringIO())
        self.assertEqual(models.Membership.objects.get(user=user).role, models.Membership.OWNER)

    def test_the_names_are_the_installers_own(self):
        """INSTALLER_OPERATOR_USERNAMES is ops/install.py's OPERATOR_ACCOUNTS_SPEC, read as source (never imported):
        an operator account the installer adds that provisioning does not know fails here."""
        source = (Path(settings.BASE_DIR) / 'ops' / 'install.py').read_text(encoding='utf-8')
        specs = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == 'OPERATOR_ACCOUNTS_SPEC' for target in node.targets)]
        self.assertEqual(len(specs), 1)
        names = {username for username, _kind, _label in ast.literal_eval(specs[0])}
        # release 1, A6 (Lane 6): the installer now makes only the human operator, and names every operator account it
        # ever made in OPERATOR_NAMES - the spec's names plus the retired ops-agent - which provisioning refuses too
        retired = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'OPERATOR_NAMES' for target in node.targets)]
        self.assertEqual(len(retired), 1)
        extras = {item.value for node in ast.walk(retired[0]) if isinstance(node, ast.Set)
                  for item in node.elts if isinstance(item, ast.Constant)}
        self.assertEqual(extras, {'ops-agent'})
        self.assertEqual(names | extras, set(operator.INSTALLER_OPERATOR_USERNAMES))


class ProvisionRecordTests(TestCase):
    """Release 1: provisioning records who ran it and, for an account that already had a membership here, the role it
    had before (C3 item 5); with --require-password-change a person's account whose password the run sets must choose
    its own at the first sign-in (B4), and an automated account never is flagged."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def secret(self, name, value):
        path = Path(self.dir.name) / name
        path.write_text(value + '\n', encoding='utf-8')
        return str(path)

    def run_command(self, *args):
        out = io.StringIO()
        call_command('provision', *args, stdout=out)
        return out.getvalue()

    def owner_and_agent(self, *extra):
        return self.run_command('--owner-username', 'owner1', '--owner-password-file', self.secret('o', OWNER_PASSWORD),
                                '--agent-username', 'agent1', '--agent-password-file', self.secret('a', AGENT_PASSWORD),
                                *extra)

    def events(self, username):
        return list(models.AuditEvent.objects.filter(event='account.provisioned', data__username=username)
                    .order_by('created_at', 'pk'))

    def test_the_run_records_who_ran_it_and_an_accounts_earlier_role(self):
        self.owner_and_agent('--by', 'Synthetic Installer Person')
        first = self.events('owner1')[0].data
        self.assertEqual((first['by'], first['role_before'], first['created']),
                         ('Synthetic Installer Person', None, True))
        self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-password-file',
                         self.secret('r', REVIEWER_PASSWORD), '--by', 'Synthetic Installer Person')
        membership = models.Membership.objects.get(user__username='demo-reviewer')
        membership.role = models.Membership.VIEWER
        membership.save(update_fields=['role'])
        self.run_command('--reviewer-username', 'demo-reviewer', '--reviewer-password-file',
                         self.secret('r', REVIEWER_PASSWORD), '--by', 'Another Person')
        again = self.events('demo-reviewer')[-1].data
        self.assertEqual((again['by'], again['role_before'], again['role'], again['created']),
                         ('Another Person', models.Membership.VIEWER, models.Membership.REVIEWER, False))

    def test_without_by_the_environments_login_is_recorded(self):
        with mock.patch.dict(os.environ, {'LOGNAME': 'synthetic-login'}):
            self.owner_and_agent()
        self.assertEqual(self.events('owner1')[0].data['by'], 'synthetic-login')

    def test_require_password_change_flags_the_people_whose_password_the_run_sets_and_never_an_agent(self):
        self.owner_and_agent('--require-password-change')
        owner, agent = models.User.objects.get(username='owner1'), models.User.objects.get(username='agent1')
        self.assertIsNotNone(owner.password_change_required_at)
        self.assertIsNone(agent.password_change_required_at)
        self.assertEqual(self.events('owner1')[0].data['password_change_required'], True)
        self.assertEqual(self.events('agent1')[0].data['password_change_required'], False)
        # a run that sets no password flags no one; --reset-passwords with the flag starts a new clock
        models.User.objects.filter(pk=owner.pk).update(password_change_required_at=None)
        self.owner_and_agent('--require-password-change')
        self.assertIsNone(models.User.objects.get(pk=owner.pk).password_change_required_at)
        self.owner_and_agent('--require-password-change', '--reset-passwords')
        self.assertIsNotNone(models.User.objects.get(pk=owner.pk).password_change_required_at)
        self.assertIsNone(models.User.objects.get(pk=agent.pk).password_change_required_at)

    def test_without_the_flag_no_account_is_flagged(self):
        self.owner_and_agent()
        self.assertFalse(models.User.objects.filter(password_change_required_at__isnull=False).exists())

class ProvisionCommand:
    """Mixin: password files in a temporary folder and the provision command's output."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def secret(self, name, value):
        path = Path(self.dir.name) / name
        path.write_text(value + '\n', encoding='utf-8')
        return str(path)

    def run_command(self, *args):
        out = io.StringIO()
        call_command('provision', *args, stdout=out)
        return out.getvalue()

    def provision(self, specialty, owner, agent):
        return self.run_command('--specialty', specialty, '--owner-username', owner,
                                '--owner-password-file', self.secret(owner, OWNER_PASSWORD),
                                '--agent-username', agent, '--agent-password-file', self.secret(agent, AGENT_PASSWORD))



class SpecialtyProvisionTests(ProvisionCommand, TestCase):
    """Owner direction 2026-11-22 (D390): Neurosurgery and Orthopedic Surgery are workspace categories beside
    Gastroenterology, each provisioned the GI way; one login serves one workspace until a switcher exists."""

    def test_each_specialty_is_its_own_category_and_workspace(self):
        self.provision('gastroenterology', 'owner1', 'agent1')
        out = self.provision('neurosurgery', 'owner-neuro', 'review-agent-neuro')
        self.assertIn('created human account owner-neuro (owner)', out)
        self.assertIn('(Neurosurgery, neurosurgery)', out)
        self.provision('orthopedic-surgery', 'owner-ortho', 'review-agent-ortho')
        self.assertEqual(sorted(models.Category.objects.values_list('slug', 'name')),
                         [('gastroenterology', 'Gastroenterology'), ('neurosurgery', 'Neurosurgery'),
                          ('orthopedic-surgery', 'Orthopedic Surgery')])
        for username, specialty in (('owner1', 'Gastroenterology'), ('owner-neuro', 'Neurosurgery'),
                                    ('owner-ortho', 'Orthopedic Surgery'), ('review-agent-ortho', 'Orthopedic Surgery')):
            membership = models.Membership.objects.get(user__username=username)
            self.assertEqual((membership.workspace.name, membership.workspace.category.name), (specialty, specialty))
        # Gastroenterology keeps the identity an installation already has
        self.assertEqual(models.Category.objects.get(slug='gastroenterology').profiles_version, 'gi-profiles@3')

    def test_the_default_stays_gastroenterology(self):
        self.run_command('--owner-username', 'owner1', '--owner-password-file', self.secret('o', OWNER_PASSWORD))
        workspace = models.Workspace.objects.get()
        self.assertEqual((workspace.name, workspace.category.slug), ('Gastroenterology', 'gastroenterology'))

    def test_one_login_serves_one_workspace(self):
        self.provision('gastroenterology', 'owner1', 'agent1')
        with self.assertRaises(CommandError) as caught:
            self.run_command('--specialty', 'neurosurgery', '--owner-username', 'owner1',
                             '--owner-password-file', self.secret('o2', OWNER_PASSWORD))
        self.assertEqual(str(caught.exception), "Account owner1 already serves the Gastroenterology workspace "
                                                "'Gastroenterology'; this run is for the Neurosurgery workspace "
                                                "'Neurosurgery' (new); one login serves one workspace until a "
                                                "workspace switcher exists (D390).")
        # refused as a whole: no Neurosurgery category or workspace is left behind
        self.assertFalse(models.Category.objects.filter(slug='neurosurgery').exists())
        self.assertEqual(models.Membership.objects.filter(user__username='owner1').count(), 1)

    def test_an_unknown_specialty_is_refused(self):
        with self.assertRaises(CommandError):
            self.run_command('--specialty', 'cardiology', '--owner-username', 'x',
                             '--owner-password-file', self.secret('x', OWNER_PASSWORD))


class WorkspaceNameTests(ProvisionCommand, TestCase):
    """A workspace is found by its name exactly as stored and a name is stored as given; a new workspace's name is not
    another specialty's name (read with white space and case aside) and no workspace of another specialty has exactly
    that name (refutation N1-2-1, N1-2-2, N2-2-1). Every refusal states facts and gives no command - except main's own
    "provision it with its owner first", where a run with the owner would make that workspace and no workspace is named
    alike (refutation N6-1-1, N6-1-2, N7-1-2, N7-1-3) - so the whole message is pinned."""

    def refusal(self, *argv):
        with self.assertRaises(CommandError) as caught:
            self.run_command(*argv)
        return str(caught.exception)

    def test_another_specialtys_exact_workspace_name_is_refused_and_a_variant_is_another_name(self):
        self.run_command('--specialty', 'neurosurgery', '--workspace-name', 'Riverside', '--owner-username', 'own-n',
                         '--owner-password-file', self.secret('n', OWNER_PASSWORD))
        self.assertEqual(self.refusal('--specialty', 'orthopedic-surgery', '--workspace-name', 'Riverside',
                                      '--owner-username', 'own-o', '--owner-password-file',
                                      self.secret('o', OWNER_PASSWORD)),
                         "The Neurosurgery workspace 'Riverside' has this name, and this run is for Orthopedic Surgery. "
                         "Named alike: 'Riverside' (Neurosurgery).")
        self.assertFalse(models.User.objects.filter(username='own-o').exists())
        # walk --workspace and verify_login compare names exactly, so a case variant is a different name to them
        out = self.run_command('--specialty', 'orthopedic-surgery', '--workspace-name', 'riverside', '--owner-username',
                               'own-o', '--owner-password-file', self.secret('o2', OWNER_PASSWORD))
        self.assertIn('(riverside, orthopedic-surgery) created', out)
        self.assertEqual(sorted(models.Workspace.objects.values_list('name', 'category__slug')),
                         [('Riverside', 'neurosurgery'), ('riverside', 'orthopedic-surgery')])

    def test_a_specialty_name_is_that_specialtys_alone(self):
        # read by letters and digits, case aside: the slug and spelling variants name the specialty (refutation N7-1-1)
        for name, specialty in (('Neurosurgery', 'Neurosurgery'), ('NEUROSURGERY', 'Neurosurgery'),
                                (' Neurosurgery', 'Neurosurgery'), ('orthopedic  surgery', 'Orthopedic Surgery'),
                                ('orthopedic-surgery', 'Orthopedic Surgery'), ('OrthopedicSurgery', 'Orthopedic Surgery'),
                                ('Neuro Surgery', 'Neurosurgery'), ('neuro-surgery', 'Neurosurgery')):
            with self.subTest(name=name):
                self.assertEqual(self.refusal('--workspace-name', name, '--owner-username', 'drneuro2',
                                              '--owner-password-file', self.secret('x', OWNER_PASSWORD)),
                                 f"{name!r} names the {specialty} specialty, and this run is for Gastroenterology.")
        for name in ('gastro-enterology', 'Gastro Enterology'):
            with self.subTest(name=name):
                self.assertEqual(self.refusal('--specialty', 'neurosurgery', '--workspace-name', name,
                                              '--owner-username', 'drneuro2', '--owner-password-file',
                                              self.secret('y', OWNER_PASSWORD)),
                                 f"{name!r} names the Gastroenterology specialty, and this run is for Neurosurgery.")
        self.assertFalse(models.Workspace.objects.exists())
        self.assertFalse(models.Category.objects.exists())

    def test_a_new_name_is_stored_as_given_and_needs_one(self):
        out = self.run_command('--specialty', 'neurosurgery', '--workspace-name', ' Spine  Center', '--owner-username',
                               'own-n', '--owner-password-file', self.secret('n', OWNER_PASSWORD))
        self.assertIn('( Spine  Center, neurosurgery) created', out)
        for name in ('', '   '):
            with self.subTest(name=name):
                self.assertEqual(self.refusal('--specialty', 'orthopedic-surgery', '--workspace-name', name,
                                              '--owner-username', 'own-o', '--owner-password-file',
                                              self.secret('o', OWNER_PASSWORD)), 'A new workspace needs a name.')
        self.assertEqual(models.Workspace.objects.count(), 1)

    def test_adding_accounts_names_the_workspace_exactly_and_states_what_reads_alike(self):
        self.provision('neurosurgery', 'owner-neuro', 'review-agent-neuro')
        self.assertEqual(self.refusal('--specialty', 'neurosurgery', '--workspace-name', 'neurosurgery',
                                      '--reviewer-username', 'drj', '--reviewer-password-file',
                                      self.secret('r', REVIEWER_PASSWORD)),
                         "No Neurosurgery workspace is named exactly 'neurosurgery'. Named alike: 'Neurosurgery' "
                         "(Neurosurgery).")
        # --specialty left out: the facts name the workspace and its specialty (refutation N1-2-2, N6-1-2)
        self.assertEqual(self.refusal('--workspace-name', 'Neurosurgery', '--reviewer-username', 'drj',
                                      '--reviewer-password-file', self.secret('r1', REVIEWER_PASSWORD)),
                         "No Gastroenterology workspace is named exactly 'Neurosurgery'. 'Neurosurgery' names the "
                         "Neurosurgery specialty, and this run is for Gastroenterology. Named alike: 'Neurosurgery' "
                         "(Neurosurgery).")
        out = self.run_command('--specialty', 'neurosurgery', '--workspace-name', 'Neurosurgery', '--reviewer-username',
                               'drj', '--reviewer-password-file', self.secret('r2', REVIEWER_PASSWORD))
        self.assertIn('created human account drj (reviewer)', out)
        self.assertIn('(Neurosurgery, neurosurgery) existing', out)
        self.assertEqual(models.Workspace.objects.count(), 1)

    def test_existing_names_are_found_exactly_as_stored(self):
        # names stored before these rules (any name as given, '' included) are reached exactly as they are
        category = models.Category.objects.create(slug='gastroenterology', name='Gastroenterology',
                                                  profiles_version='gi-profiles@3')
        spaced = models.Workspace.objects.create(category=category, name='GI  Clinic ')
        plain = models.Workspace.objects.create(category=category, name='GI Clinic')
        empty = models.Workspace.objects.create(category=category, name='')
        for name, workspace, user in (('GI  Clinic ', spaced, 'drz'), ('GI Clinic', plain, 'dry'), ('', empty, 'dre')):
            with self.subTest(name=name):
                self.run_command('--workspace-name', name, '--reviewer-username', user,
                                 '--reviewer-password-file', self.secret(user, REVIEWER_PASSWORD))
                self.assertEqual(models.Membership.objects.get(user__username=user).workspace, workspace)
        self.assertEqual(self.refusal('--workspace-name', 'GI  Clinic', '--reviewer-username', 'drx',
                                      '--reviewer-password-file', self.secret('x', REVIEWER_PASSWORD)),
                         "No Gastroenterology workspace is named exactly 'GI  Clinic'. Named alike: 'GI  Clinic ' "
                         "(Gastroenterology), 'GI Clinic' (Gastroenterology).")
        # with an owner, a name not stored is a new workspace, as it always was; nobody joins 'GI Clinic' or 'GI  Clinic '
        out = self.run_command('--workspace-name', 'GI  Clinic', '--owner-username', 'drowner2',
                               '--owner-password-file', self.secret('o', OWNER_PASSWORD))
        self.assertIn('(GI  Clinic, gastroenterology) created', out)
        self.assertEqual(models.Membership.objects.get(user__username='drowner2').workspace.name, 'GI  Clinic')
        self.assertEqual(models.Membership.objects.filter(workspace__in=[spaced, plain]).count(), 2)

    def test_an_old_workspace_named_like_a_specialty_captures_nothing(self):
        # refutation N4-1-1: a Gastroenterology workspace stored before these rules under a specialty's name (spacing
        # aside) takes no member asking for that specialty's name, and the specialty's own workspace is its own
        category = models.Category.objects.create(slug='gastroenterology', name='Gastroenterology',
                                                  profiles_version='gi-profiles@3')
        old = models.Workspace.objects.create(category=category, name='Orthopedic  Surgery')
        self.provision('orthopedic-surgery', 'drortho', 'agent-ortho')
        self.assertEqual(models.Membership.objects.get(user__username='drortho').workspace.category.slug,
                         'orthopedic-surgery')
        self.assertFalse(models.Membership.objects.filter(workspace=old).exists())
        self.assertEqual(self.refusal('--workspace-name', 'Orthopedic Surgery', '--reviewer-username', 'drgi',
                                      '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD)),
                         "No Gastroenterology workspace is named exactly 'Orthopedic Surgery'. 'Orthopedic Surgery' "
                         "names the Orthopedic Surgery specialty, and this run is for Gastroenterology. Named alike: "
                         "'Orthopedic  Surgery' (Gastroenterology), 'Orthopedic Surgery' (Orthopedic Surgery).")

    def test_an_account_already_in_several_workspaces_keeps_working_where_it_is(self):
        # refutation N5-1-6: an earlier installation's agent in two workspaces can have its password rotated in either;
        # it is only never ADDED to another workspace, reactivation included (refutation N6-1-8)
        category = models.Category.objects.create(slug='gastroenterology', name='Gastroenterology',
                                                  profiles_version='gi-profiles@3')
        first = models.Workspace.objects.create(category=category, name='Gastroenterology')
        second = models.Workspace.objects.create(category=category, name='GI Demo')
        agent = models.User.objects.create_user(username='review-agent', password='old-Pass-0rd-1',
                                                actor_kind=models.User.AGENT)
        for workspace in (first, second):
            models.Membership.objects.create(user=agent, workspace=workspace, role=models.Membership.REVIEWER)
        out = self.run_command('--workspace-name', 'GI Demo', '--owner-username', 'owner2', '--owner-password-file',
                               self.secret('o', OWNER_PASSWORD), '--agent-username', 'review-agent',
                               '--agent-password-file', self.secret('a', AGENT_PASSWORD), '--reset-passwords')
        self.assertIn('kept agent account review-agent (reviewer)', out)
        agent.refresh_from_db()
        self.assertTrue(agent.check_password(AGENT_PASSWORD))
        third = models.Workspace.objects.create(category=category, name='GI Third')
        models.Membership.objects.create(user=agent, workspace=third, role=models.Membership.REVIEWER, active=False)
        self.assertEqual(self.refusal('--workspace-name', 'GI Third', '--owner-username', 'owner3',
                                      '--owner-password-file', self.secret('o3', OWNER_PASSWORD), '--agent-username',
                                      'review-agent', '--agent-password-file', self.secret('a3', AGENT_PASSWORD)),
                         "Account review-agent already serves the Gastroenterology workspace 'GI Demo', the "
                         "Gastroenterology workspace 'Gastroenterology'; this run is for the Gastroenterology workspace "
                         "'GI Third'; one login serves one workspace until a workspace switcher exists (D390).")
        self.assertFalse(models.Membership.objects.filter(workspace=third, active=True).exists())
        self.assertFalse(models.User.objects.filter(username='owner3').exists())

    def test_adding_accounts_states_the_rule_an_owner_run_would_meet(self):
        # main's "provision it with its owner first" only where an owner run would make the workspace (refutation N6-1-2)
        self.run_command('--specialty', 'neurosurgery', '--workspace-name', 'Riverside', '--owner-username', 'own-n',
                         '--owner-password-file', self.secret('n', OWNER_PASSWORD))
        self.assertEqual(self.refusal('--workspace-name', 'Riverside', '--reviewer-username', 'drj',
                                      '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD)),
                         "No Gastroenterology workspace is named exactly 'Riverside'. The Neurosurgery workspace "
                         "'Riverside' has this name, and this run is for Gastroenterology. Named alike: 'Riverside' "
                         "(Neurosurgery).")
        self.assertEqual(self.refusal('--specialty', 'orthopedic-surgery', '--workspace-name', 'Neurosurgery',
                                      '--reviewer-username', 'drj', '--reviewer-password-file',
                                      self.secret('r2', REVIEWER_PASSWORD)),
                         "No Orthopedic Surgery workspace is named exactly 'Neurosurgery'. 'Neurosurgery' names the "
                         "Neurosurgery specialty, and this run is for Orthopedic Surgery.")
        self.assertEqual(self.refusal('--workspace-name', '', '--reviewer-username', 'drj', '--reviewer-password-file',
                                      self.secret('r3', REVIEWER_PASSWORD)),
                         "No Gastroenterology workspace is named exactly ''. A new workspace needs a name.")
        self.assertEqual(self.refusal('--workspace-name', 'Lakeside', '--reviewer-username', 'drj',
                                      '--reviewer-password-file', self.secret('r4', REVIEWER_PASSWORD)),
                         "No workspace named 'Lakeside' exists; provision it with its owner first.")
        self.assertFalse(models.User.objects.filter(username='drj').exists())

    def test_an_owner_run_refused_names_the_workspaces_named_alike(self):
        # refutation N7-1-4: acting on "this run is for Gastroenterology" never meets a workspace no refusal named
        self.provision('neurosurgery', 'owner-neuro', 'review-agent-neuro')
        self.assertEqual(self.refusal('--workspace-name', 'Neurosurgery', '--owner-username', 'drb',
                                      '--owner-password-file', self.secret('b', OWNER_PASSWORD)),
                         "'Neurosurgery' names the Neurosurgery specialty, and this run is for Gastroenterology. "
                         "Named alike: 'Neurosurgery' (Neurosurgery).")

    def test_a_refused_run_prints_no_account(self):
        # refutation N7-1-6: the account lines are written once every account has passed
        self.provision('neurosurgery', 'owner-neuro', 'review-agent-neuro')
        out = io.StringIO()
        with self.assertRaises(CommandError):
            call_command('provision', '--specialty', 'orthopedic-surgery', '--workspace-name', 'Lakeside',
                         '--owner-username', 'o3', '--owner-password-file', self.secret('o3', OWNER_PASSWORD),
                         '--agent-username', 'review-agent-neuro', '--agent-password-file',
                         self.secret('a3', AGENT_PASSWORD), stdout=out)
        self.assertEqual(out.getvalue(), '')
        self.assertFalse(models.User.objects.filter(username='o3').exists())

    def test_a_name_without_letters_or_digits_is_named_alike_to_nothing(self):
        category = models.Category.objects.create(slug='gastroenterology', name='Gastroenterology',
                                                  profiles_version='gi-profiles@3')
        models.Workspace.objects.create(category=category, name='---')
        self.assertEqual(self.refusal('--workspace-name', '', '--reviewer-username', 'drj', '--reviewer-password-file',
                                      self.secret('r', REVIEWER_PASSWORD)),
                         "No Gastroenterology workspace is named exactly ''. A new workspace needs a name.")

    def test_a_name_that_starts_with_a_dash_is_a_name(self):
        # refutation N7-1-7: the installer passes '--workspace-name=<name>', which provision reads as that name
        out = self.run_command('--specialty', 'orthopedic-surgery', '--workspace-name=-Spine', '--owner-username',
                               'own-o', '--owner-password-file', self.secret('o', OWNER_PASSWORD))
        self.assertIn('(-Spine, orthopedic-surgery) created', out)

    def test_a_run_takes_the_provisioning_lock_before_anything_else(self):
        # refutation N5-1-4: two runs at once are serialized, so both cannot pass the name rules and both create
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as queries:
            self.provision('neurosurgery', 'owner-neuro', 'review-agent-neuro')
        statements = [query['sql'] for query in queries.captured_queries
                      if not query['sql'].upper().startswith(('SAVEPOINT', 'RELEASE SAVEPOINT'))]
        self.assertIn('pg_advisory_xact_lock', statements[0])


class VeinAndBariatricsProvisionTests(ProvisionCommand, TestCase):
    """Owner direction 2026-12-03 (D558): Vascular surgery (vein) and Bariatrics (weight loss) are workspace categories
    beside Gastroenterology, Neurosurgery and Orthopedic Surgery, each provisioned as those are (D390): its own category
    and workspace, an owner and a review agent, and one login serving one workspace - so a new practice's people never
    reach another practice."""

    VEIN, BARIATRICS = 'vascular-surgery-vein', 'bariatrics-weight-loss'
    VEIN_NAME, BARIATRICS_NAME = 'Vascular surgery (vein)', 'Bariatrics (weight loss)'

    def refusal(self, *argv):
        with self.assertRaises(CommandError) as caught:
            self.run_command(*argv)
        return str(caught.exception)

    def test_each_new_specialty_is_its_own_category_and_workspace(self):
        self.provision('gastroenterology', 'owner1', 'agent1')
        self.provision('neurosurgery', 'owner-neuro', 'review-agent-neuro')
        self.provision('orthopedic-surgery', 'owner-ortho', 'review-agent-ortho')
        out = self.provision(self.VEIN, 'owner-vein', 'review-agent-vein')
        self.assertEqual(out, 'created human account owner-vein (owner)\n'
                              'created agent account review-agent-vein (reviewer)\n'
                              f'workspace {models.Workspace.objects.get(category__slug=self.VEIN).pk} '
                              '(Vascular surgery (vein), vascular-surgery-vein) created\n')
        out = self.provision(self.BARIATRICS, 'owner-bariatrics', 'review-agent-bariatrics')
        self.assertIn('created human account owner-bariatrics (owner)', out)
        self.assertIn('(Bariatrics (weight loss), bariatrics-weight-loss) created', out)
        self.assertEqual(sorted(models.Category.objects.values_list('slug', 'name', 'profiles_version')),
                         [('bariatrics-weight-loss', 'Bariatrics (weight loss)', 'fable-coding@1'),
                          ('gastroenterology', 'Gastroenterology', 'gi-profiles@3'),
                          ('neurosurgery', 'Neurosurgery', 'fable-coding@1'),
                          ('orthopedic-surgery', 'Orthopedic Surgery', 'fable-coding@1'),
                          ('vascular-surgery-vein', 'Vascular surgery (vein)', 'fable-coding@1')])
        # each new workspace holds its own owner and agent and nobody else; every account serves one workspace
        for slug, name, owner, agent in ((self.VEIN, self.VEIN_NAME, 'owner-vein', 'review-agent-vein'),
                                         (self.BARIATRICS, self.BARIATRICS_NAME, 'owner-bariatrics',
                                          'review-agent-bariatrics')):
            with self.subTest(specialty=name):
                workspace = models.Workspace.objects.get(category__slug=slug)
                self.assertEqual(workspace.name, name)
                self.assertTrue(workspace.synthetic_only)
                self.assertEqual(sorted(workspace.memberships.values_list('user__username', 'role', 'active',
                                                                          'user__actor_kind')),
                                 [(owner, 'owner', True, 'human'), (agent, 'reviewer', True, 'agent')])
        for user in models.User.objects.all():
            with self.subTest(user=user.username):
                self.assertEqual(user.memberships.count(), 1)
        # a second run is idempotent: the accounts kept, the workspace existing, no category or workspace added
        out = self.provision(self.VEIN, 'owner-vein', 'review-agent-vein')
        self.assertIn('kept human account owner-vein (owner)', out)
        self.assertIn('(Vascular surgery (vein), vascular-surgery-vein) existing', out)
        self.assertEqual((models.Category.objects.count(), models.Workspace.objects.count()), (5, 5))

    def test_a_new_specialtys_login_never_joins_another_practice(self):
        self.provision('gastroenterology', 'owner1', 'agent1')
        self.provision(self.VEIN, 'owner-vein', 'review-agent-vein')
        self.provision(self.BARIATRICS, 'owner-bariatrics', 'review-agent-bariatrics')
        before = sorted(models.Membership.objects.values_list('user__username', 'workspace__name', 'role', 'active'))
        # the vein owner as a reviewer of the bariatrics practice; the bariatrics agent as the vein practice's agent;
        # Gastroenterology's owner into the vein practice
        self.assertEqual(self.refusal('--specialty', self.BARIATRICS, '--workspace-name', self.BARIATRICS_NAME,
                                      '--reviewer-username', 'owner-vein', '--reviewer-password-file',
                                      self.secret('r', REVIEWER_PASSWORD)),
                         "Account owner-vein already serves the Vascular surgery (vein) workspace 'Vascular surgery "
                         "(vein)'; this run is for the Bariatrics (weight loss) workspace 'Bariatrics (weight loss)'; "
                         "one login serves one workspace until a workspace switcher exists (D390).")
        self.assertEqual(self.refusal('--specialty', self.VEIN, '--owner-username', 'owner-vein',
                                      '--owner-password-file', self.secret('o', OWNER_PASSWORD),
                                      '--agent-username', 'review-agent-bariatrics',
                                      '--agent-password-file', self.secret('a', AGENT_PASSWORD)),
                         "Account review-agent-bariatrics already serves the Bariatrics (weight loss) workspace "
                         "'Bariatrics (weight loss)'; this run is for the Vascular surgery (vein) workspace 'Vascular "
                         "surgery (vein)'; one login serves one workspace until a workspace switcher exists (D390).")
        self.assertEqual(self.refusal('--specialty', self.VEIN, '--owner-username', 'owner1', '--owner-password-file',
                                      self.secret('o1', OWNER_PASSWORD)),
                         "Account owner1 already serves the Gastroenterology workspace 'Gastroenterology'; this run is "
                         "for the Vascular surgery (vein) workspace 'Vascular surgery (vein)'; one login serves one "
                         "workspace until a workspace switcher exists (D390).")
        # refused as a whole: nothing joined, nothing changed, no password set
        self.assertEqual(sorted(models.Membership.objects.values_list('user__username', 'workspace__name', 'role',
                                                                      'active')), before)
        self.assertTrue(models.User.objects.get(username='owner-vein').check_password(OWNER_PASSWORD))

    def test_the_new_specialty_names_are_theirs_alone(self):
        # read by letters and digits, case aside: the slug and spelling variants name the specialty (refutation N7-1-1)
        for name, specialty in (('Vascular surgery (vein)', self.VEIN_NAME), ('vascular-surgery-vein', self.VEIN_NAME),
                                ('VASCULAR SURGERY VEIN', self.VEIN_NAME), ('Vascular Surgery (Vein)', self.VEIN_NAME),
                                ('Bariatrics (weight loss)', self.BARIATRICS_NAME),
                                ('bariatrics-weight-loss', self.BARIATRICS_NAME),
                                ('Bariatrics Weight-Loss', self.BARIATRICS_NAME)):
            with self.subTest(name=name):
                self.assertEqual(self.refusal('--workspace-name', name, '--owner-username', 'drgi',
                                              '--owner-password-file', self.secret('g', OWNER_PASSWORD)),
                                 f"{name!r} names the {specialty} specialty, and this run is for Gastroenterology.")
        self.assertEqual(self.refusal('--specialty', self.VEIN, '--workspace-name', 'Bariatrics (Weight Loss)',
                                      '--owner-username', 'drv', '--owner-password-file',
                                      self.secret('v', OWNER_PASSWORD)),
                         "'Bariatrics (Weight Loss)' names the Bariatrics (weight loss) specialty, and this run is for "
                         "Vascular surgery (vein).")
        self.assertEqual(self.refusal('--specialty', self.BARIATRICS, '--workspace-name', 'Neurosurgery',
                                      '--owner-username', 'drb', '--owner-password-file',
                                      self.secret('b', OWNER_PASSWORD)),
                         "'Neurosurgery' names the Neurosurgery specialty, and this run is for Bariatrics (weight "
                         "loss).")
        self.assertFalse(models.Workspace.objects.exists())
        self.assertFalse(models.Category.objects.exists())
        # a practice's own name is its own: a second vein practice under another name is a new workspace
        out = self.run_command('--specialty', self.VEIN, '--workspace-name', 'Lakeshore Vein Clinic',
                               '--owner-username', 'own-lv', '--owner-password-file',
                               self.secret('lv', OWNER_PASSWORD))
        self.assertIn('(Lakeshore Vein Clinic, vascular-surgery-vein) created', out)

    def test_each_specialtys_slug_is_its_names_letters_and_digits_joined_by_hyphens(self):
        # so provisioning's name rules (_read) and the console's read a slug and its name alike
        from django.utils.text import slugify

        from studio.management.commands import provision
        self.assertEqual(sorted(provision.SPECIALTIES), ['anesthesia', 'bariatrics-weight-loss', 'gastroenterology',
                                                         'neurosurgery', 'ophthalmology-eyes', 'orthopedic-surgery',
                                                         'vascular-surgery-vein'])
        for slug, (name, _) in provision.SPECIALTIES.items():
            with self.subTest(slug=slug):
                self.assertEqual(slugify(name), slug)
                self.assertEqual(provision._read(slug), provision._read(name))


class OphthalmologyEyesProvisionTests(ProvisionCommand, TestCase):
    """Owner direction 2026-12-18 (D1120): Ophthalmology (eyes) is a workspace category beside the other five,
    provisioned as they are (D390, D558): its own category and workspace, an owner and a review agent (owner-eyes and
    review-agent-eyes), and one login serving one workspace - so the new practice's people never reach another
    practice."""

    EYES, EYES_NAME = 'ophthalmology-eyes', 'Ophthalmology (eyes)'

    def refusal(self, *argv):
        with self.assertRaises(CommandError) as caught:
            self.run_command(*argv)
        return str(caught.exception)

    def test_the_new_specialty_is_its_own_category_and_workspace(self):
        for slug, owner, agent in (('gastroenterology', 'owner1', 'agent1'),
                                   ('neurosurgery', 'owner-neuro', 'review-agent-neuro'),
                                   ('orthopedic-surgery', 'owner-ortho', 'review-agent-ortho'),
                                   ('vascular-surgery-vein', 'owner-vein', 'review-agent-vein'),
                                   ('bariatrics-weight-loss', 'owner-bariatrics', 'review-agent-bariatrics')):
            self.provision(slug, owner, agent)
        out = self.provision(self.EYES, 'owner-eyes', 'review-agent-eyes')
        self.assertEqual(out, 'created human account owner-eyes (owner)\n'
                              'created agent account review-agent-eyes (reviewer)\n'
                              f'workspace {models.Workspace.objects.get(category__slug=self.EYES).pk} '
                              '(Ophthalmology (eyes), ophthalmology-eyes) created\n')
        self.assertEqual(sorted(models.Category.objects.values_list('slug', 'name', 'profiles_version')),
                         [('bariatrics-weight-loss', 'Bariatrics (weight loss)', 'fable-coding@1'),
                          ('gastroenterology', 'Gastroenterology', 'gi-profiles@3'),
                          ('neurosurgery', 'Neurosurgery', 'fable-coding@1'),
                          ('ophthalmology-eyes', 'Ophthalmology (eyes)', 'fable-coding@1'),
                          ('orthopedic-surgery', 'Orthopedic Surgery', 'fable-coding@1'),
                          ('vascular-surgery-vein', 'Vascular surgery (vein)', 'fable-coding@1')])
        # the new workspace holds its own owner and agent and nobody else; every account serves one workspace
        workspace = models.Workspace.objects.get(category__slug=self.EYES)
        self.assertEqual(workspace.name, self.EYES_NAME)
        self.assertTrue(workspace.synthetic_only)
        self.assertEqual(sorted(workspace.memberships.values_list('user__username', 'role', 'active',
                                                                  'user__actor_kind')),
                         [('owner-eyes', 'owner', True, 'human'), ('review-agent-eyes', 'reviewer', True, 'agent')])
        for user in models.User.objects.all():
            with self.subTest(user=user.username):
                self.assertEqual(user.memberships.count(), 1)
        # a second run is idempotent: the accounts kept, the workspace existing, no category or workspace added
        out = self.provision(self.EYES, 'owner-eyes', 'review-agent-eyes')
        self.assertIn('kept human account owner-eyes (owner)', out)
        self.assertIn('kept agent account review-agent-eyes (reviewer)', out)
        self.assertIn('(Ophthalmology (eyes), ophthalmology-eyes) existing', out)
        self.assertEqual((models.Category.objects.count(), models.Workspace.objects.count()), (6, 6))

    def test_the_new_specialtys_logins_never_join_another_practice(self):
        self.provision('gastroenterology', 'owner1', 'agent1')
        self.provision('vascular-surgery-vein', 'owner-vein', 'review-agent-vein')
        self.provision(self.EYES, 'owner-eyes', 'review-agent-eyes')
        before = sorted(models.Membership.objects.values_list('user__username', 'workspace__name', 'role', 'active'))
        # the eye practice's owner as a reviewer of the vein practice; the vein agent as the eye practice's agent;
        # Gastroenterology's owner into the eye practice
        self.assertEqual(self.refusal('--specialty', 'vascular-surgery-vein', '--workspace-name',
                                      'Vascular surgery (vein)', '--reviewer-username', 'owner-eyes',
                                      '--reviewer-password-file', self.secret('r', REVIEWER_PASSWORD)),
                         "Account owner-eyes already serves the Ophthalmology (eyes) workspace 'Ophthalmology "
                         "(eyes)'; this run is for the Vascular surgery (vein) workspace 'Vascular surgery (vein)'; "
                         "one login serves one workspace until a workspace switcher exists (D390).")
        self.assertEqual(self.refusal('--specialty', self.EYES, '--owner-username', 'owner-eyes',
                                      '--owner-password-file', self.secret('o', OWNER_PASSWORD),
                                      '--agent-username', 'review-agent-vein',
                                      '--agent-password-file', self.secret('a', AGENT_PASSWORD)),
                         "Account review-agent-vein already serves the Vascular surgery (vein) workspace 'Vascular "
                         "surgery (vein)'; this run is for the Ophthalmology (eyes) workspace 'Ophthalmology "
                         "(eyes)'; one login serves one workspace until a workspace switcher exists (D390).")
        self.assertEqual(self.refusal('--specialty', self.EYES, '--owner-username', 'owner1', '--owner-password-file',
                                      self.secret('o1', OWNER_PASSWORD)),
                         "Account owner1 already serves the Gastroenterology workspace 'Gastroenterology'; this run is "
                         "for the Ophthalmology (eyes) workspace 'Ophthalmology (eyes)'; one login serves one "
                         "workspace until a workspace switcher exists (D390).")
        # refused as a whole: nothing joined, nothing changed, no password set
        self.assertEqual(sorted(models.Membership.objects.values_list('user__username', 'workspace__name', 'role',
                                                                      'active')), before)
        self.assertTrue(models.User.objects.get(username='owner-eyes').check_password(OWNER_PASSWORD))

    def test_the_new_specialtys_names_are_its_alone(self):
        # read by letters and digits, case aside: the slug and spelling variants name the specialty (refutation
        # N7-1-1), and so does each part of its name - the word before its bracket and the word inside (REPAIR-1, TEN-1)
        for name in ('Ophthalmology (eyes)', 'ophthalmology-eyes', 'OPHTHALMOLOGY EYES', 'Ophthalmology (Eyes)',
                     'Ophthalmology', 'Eyes', 'North Shore Ophthalmology'):
            with self.subTest(name=name):
                self.assertEqual(self.refusal('--workspace-name', name, '--owner-username', 'drgi',
                                              '--owner-password-file', self.secret('g', OWNER_PASSWORD)),
                                 f"{name!r} names the {self.EYES_NAME} specialty, and this run is for "
                                 "Gastroenterology.")
        self.assertEqual(self.refusal('--specialty', self.EYES, '--workspace-name', 'Bariatrics (Weight Loss)',
                                      '--owner-username', 'dre', '--owner-password-file',
                                      self.secret('e', OWNER_PASSWORD)),
                         "'Bariatrics (Weight Loss)' names the Bariatrics (weight loss) specialty, and this run is for "
                         "Ophthalmology (eyes).")
        self.assertFalse(models.Workspace.objects.exists())
        self.assertFalse(models.Category.objects.exists())
        # a practice's own name is its own: a second eye practice under another name is a new workspace
        out = self.run_command('--specialty', self.EYES, '--workspace-name', 'Lakeshore Eye Center',
                               '--owner-username', 'own-le', '--owner-password-file',
                               self.secret('le', OWNER_PASSWORD))
        self.assertIn('(Lakeshore Eye Center, ophthalmology-eyes) created', out)


class AnesthesiaProvisionTests(ProvisionCommand, TestCase):
    """The owner's D960 (2026-12-16; rulings R1 to R3, 2026-12-17): Anesthesia is a workspace category beside the six,
    provisioned as they are (D390) - its own category ('anesthesia', 'Anesthesia', 'fable-coding@1') and workspace, an
    owner and a review agent, and one login serving one workspace - and a practice of its own (R2)."""

    def test_anesthesia_is_its_own_category_and_workspace(self):
        self.provision('gastroenterology', 'owner1', 'agent1')
        out = self.provision('anesthesia', 'owner-anesthesia', 'review-agent-anesthesia')
        workspace = models.Workspace.objects.get(category__slug='anesthesia')
        self.assertEqual(out, 'created human account owner-anesthesia (owner)\n'
                              'created agent account review-agent-anesthesia (reviewer)\n'
                              f'workspace {workspace.pk} (Anesthesia, anesthesia) created\n')
        self.assertEqual(sorted(models.Category.objects.values_list('slug', 'name', 'profiles_version')),
                         [('anesthesia', 'Anesthesia', 'fable-coding@1'),
                          ('gastroenterology', 'Gastroenterology', 'gi-profiles@3')])
        self.assertEqual((workspace.name, workspace.synthetic_only, workspace.added_specialties),
                         ('Anesthesia', True, None))
        self.assertEqual(sorted(workspace.memberships.values_list('user__username', 'role', 'active',
                                                                  'user__actor_kind')),
                         [('owner-anesthesia', 'owner', True, 'human'),
                          ('review-agent-anesthesia', 'reviewer', True, 'agent')])
        for user in models.User.objects.all():
            with self.subTest(user=user.username):
                self.assertEqual(user.memberships.count(), 1)
        # a second run is idempotent
        out = self.provision('anesthesia', 'owner-anesthesia', 'review-agent-anesthesia')
        self.assertIn('kept human account owner-anesthesia (owner)', out)
        self.assertIn('(Anesthesia, anesthesia) existing', out)
        self.assertEqual((models.Category.objects.count(), models.Workspace.objects.count()), (2, 2))

    def test_the_anesthesia_name_is_its_own(self):
        # read by letters and digits, case aside: its slug and spelling variants name it (refutation N7-1-1)
        for name in ('Anesthesia', 'anesthesia', 'ANESTHESIA', 'Anesthesia.'):
            with self.subTest(name=name):
                with self.assertRaises(CommandError) as caught:
                    self.run_command('--workspace-name', name, '--owner-username', 'drgi', '--owner-password-file',
                                     self.secret('g', OWNER_PASSWORD))
                self.assertEqual(str(caught.exception),
                                 f"{name!r} names the Anesthesia specialty, and this run is for Gastroenterology.")
        self.assertFalse(models.Workspace.objects.exists())
        out = self.run_command('--specialty', 'anesthesia', '--workspace-name', 'Lakeshore Anesthesia Group',
                               '--owner-username', 'own-la', '--owner-password-file', self.secret('la', OWNER_PASSWORD))
        self.assertIn('(Lakeshore Anesthesia Group, anesthesia) created', out)

    def test_neither_the_eye_nor_the_anesthesia_name_is_the_others(self):
        # the S6 merge of main (the owner's D1120, Ophthalmology (eyes)) into the anesthesia build: each of the two
        # specialties' names is its own, read by provisioning's one rule (_new_name_problem): a new anesthesia practice
        # is never named for eyes, nor a new eye practice for anesthesia
        for slug, name, named, run_for in (
                ('anesthesia', 'Ophthalmology (eyes)', 'Ophthalmology (eyes)', 'Anesthesia'),
                ('anesthesia', 'North Shore Eyes', 'Ophthalmology (eyes)', 'Anesthesia'),
                ('ophthalmology-eyes', 'Anesthesia', 'Anesthesia', 'Ophthalmology (eyes)'),
                ('ophthalmology-eyes', 'Lakeshore Anesthesia Group', 'Anesthesia', 'Ophthalmology (eyes)')):
            with self.subTest(slug=slug, name=name):
                with self.assertRaises(CommandError) as caught:
                    self.run_command('--specialty', slug, '--workspace-name', name, '--owner-username', 'own-x',
                                     '--owner-password-file', self.secret('x', OWNER_PASSWORD))
                self.assertEqual(str(caught.exception),
                                 f"{name!r} names the {named} specialty, and this run is for {run_for}.")
        self.assertFalse(models.Workspace.objects.exists())
