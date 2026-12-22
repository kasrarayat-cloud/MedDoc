"""Create a specialty's workspace and its accounts, idempotently.

The specialties (owner directions of 2026-10-23, 2026-11-22, 2026-12-03, 2026-12-16 and 2026-12-18, DECISIONS D390,
D558, D960 and D1120): Gastroenterology, Neurosurgery, Orthopedic Surgery, Vascular surgery (vein), Bariatrics (weight
loss), Ophthalmology (eyes) and Anesthesia, each a workspace category. A workspace's specialty is a label - the page
and the PDF report show it - and the coder's requests never name it (an anesthesia round is sent anesthesia's own
texts, below): the same reader and checker code every specialty, with no engine, code list or routing (D358); which
model each step asks, an anesthesia round's among them, is the installation's own setting (settings.CODER_MODEL and
MODEL_*). The specialty check (D572; studio.specialty.gate, ARCHITECTURE.md 5.3a) does read it on the coding path:
before a document's first coding it reads the practice's specialties, to stop a document that is not the practice's
own. Release 3's features read it too (FEATURES-SPEC D-F-55): studio.features.for_workspace reads the category's slug to tell whether release 3's two
features (ICD-10-CM diagnoses, and answers found in the document) act in that workspace at all
(settings.FEATURE_SPECIALTIES) - unless the scope is 'all', every workspace category, which release 3 installs (the
owner's D459, the lead's D-X-92): then every specialty provisioned here, and any added later, is inside the features'
scope, and no slug is read. It changes no code and no instruction, and every workspace in scope is sent the same
requests. And anesthesia's, the second named exception after D-F-55 (ruling R1 on the owner's D960,
docs/foundation/rulings/2026-12-17-cpt-studio-anesthesia.md): studio.features.anesthesia_for tells an anesthesia
workspace, a round made in it with ICD-10 on is marked 'anesthesia@1' when it is made (studio.jobs.context_snapshot),
and by that mark it is to be sent the anesthesia texts; the coders still code every line, with no code list. An
anesthesia practice stands alone (ruling R2): it is never mixed with another specialty (studio.specialty.change).

One login serves one workspace until a workspace switcher exists (D390): a run never adds an account to a second
workspace (an account an earlier installation put in several keeps working there), so nobody is left seeing the wrong
workspace's documents.

A workspace is found by its name exactly as stored, and a name is stored as given. A NEW workspace needs a name that does
not name another specialty (read by its letters and digits, case aside, so its slug and spelling variants count:
--specialty left out), and that no workspace of another specialty has exactly, so a check that knows a workspace by its
name (walk --workspace, verify_login) knows its specialty too. A refusal states what is in the way, with the workspaces
named alike; it gives no command, except main's own "provision it with its owner first" where a run with the owner
would make that workspace and no workspace is named alike.

Passwords are read from files (never argv, never printed). An existing account
keeps its password unless --reset-passwords is given.

A human reviewer (for example a doctor's demonstration account, owner decision
2026-10-28) is added to the existing workspace with --reviewer-username and
--reviewer-password-file; the owner arguments may then be left out, and the
workspace must already exist.

Release 1: every account's audit row records who ran the run (--by, a person's name; left out, the login the
environment names, else the uid - grant_operator.by_label) and, for an account that already had a membership here, the
role it had before (C3 item 5). With --require-password-change, every person's account whose password this run sets
(a new one, or any with --reset-passwords) must choose its own at the first sign-in, within
STAFF_PASSWORD_UNUSED_SECONDS: password_change_required_at starts that clock (B4). An automated account is never
flagged (B4 step 6): it exists for the release walk.

An operator's account is refused in every role - the owner, the agent and the reviewer - before anything is read or
written (release 1, the installer lens; studio.operator.operator_account_reason). That covers an account named in the
installer's operator accounts (ops/install.py OPERATOR_ACCOUNTS_SPEC), whether or not it exists yet, and an account
that holds an operator grant. So provisioning never makes an operator a member of a practice and never sets an
operator's password, and the installer has no operator password to write anywhere.
"""
from pathlib import Path

from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from django.utils import timezone

from studio import audit, models, operator
from studio.management.commands.grant_operator import by_label

# Each specialty's category: slug -> (name, profiles_version). Gastroenterology keeps the identity studio/gi/profiles.py
# defined (that module went with the earlier pipeline, DECISIONS D351-D352), so provisioning finds, and leaves as it is,
# the category an installation already has. profiles_version is a label that nothing reads. A slug is its name's letters
# and digits joined by hyphens (django.utils.text.slugify of the name), so the name rules below (_read) read a slug and
# its name alike. Vascular surgery (vein) and Bariatrics (weight loss) are the owner's D558 (2026-12-03) and
# Ophthalmology (eyes) his D1120 (2026-12-18), each named as the lead offered it; Anesthesia is his D960 (2026-12-16;
# ruling R1, 2026-12-17).
SPECIALTIES = {
    'gastroenterology': ('Gastroenterology', 'gi-profiles@3'),
    'neurosurgery': ('Neurosurgery', 'fable-coding@1'),
    'orthopedic-surgery': ('Orthopedic Surgery', 'fable-coding@1'),
    'vascular-surgery-vein': ('Vascular surgery (vein)', 'fable-coding@1'),
    'bariatrics-weight-loss': ('Bariatrics (weight loss)', 'fable-coding@1'),
    'ophthalmology-eyes': ('Ophthalmology (eyes)', 'fable-coding@1'),
    'anesthesia': ('Anesthesia', 'fable-coding@1'),
}
CATEGORY_SLUG = 'gastroenterology'
CATEGORY_NAME, PROFILES_VERSION = SPECIALTIES[CATEGORY_SLUG]
# one provisioning run at a time (a transaction-level PostgreSQL advisory lock, apart from studio/jobs.py's provider slots)
PROVISION_LOCK = 0x4350545350524F56  # 'CPTSPROV'


def _read(name: str) -> str:
    """A name as an operator or member reads it: its letters and digits, letter case aside (str.casefold, then
    str.isalnum), so 'Orthopedic Surgery', 'orthopedic-surgery' and 'OrthopedicSurgery' read the same (refutation
    N7-1-1). Look-alike letters of other scripts are not folded: the operator names workspaces."""
    return ''.join(ch for ch in name.casefold() if ch.isalnum())


def _words(name: str) -> list:
    """The words of ``name`` as _read reads it: each run of its letters and digits, letter case aside."""
    words, word = [], ''
    for ch in name.casefold():
        if ch.isalnum():
            word += ch
        elif word:
            words.append(word)
            word = ''
    return [*words, word] if word else words


def specialty_names(name: str) -> list:
    """A specialty's names as the name rules read them (REPAIR-1, TEN-1; D575's F1-1): its whole name and each part of
    it - the words before its bracket and the words inside ('Vascular surgery (vein)': 'Vascular surgery' and 'vein';
    'Bariatrics (weight loss)': 'Bariatrics' and 'weight loss') - so a short name counts as the specialty's name. Read
    from the name CPT Studio writes for it, never from a list of words (D568)."""
    parts = (part.strip() for part in name.replace(')', '(').split('('))
    return [name, *(part for part in parts if part and part != name)]


def names_any(words: list, names, read) -> bool:
    """Whether a run of consecutive ``words``, joined, reads (by ``read``) as one of ``names``: a specialty's name held
    in a workspace's name as whole words, its spacing and punctuation aside (REPAIR-1, TEN-1)."""
    readings = {read(name) for name in names} - {''}
    return any(''.join(words[start:end]) in readings
               for start in range(len(words)) for end in range(start + 1, len(words) + 1))


def _named_alike(workspace_name: str) -> str:
    """" Named alike: ..." - every workspace, of any specialty, whose name reads the same as ``workspace_name`` (_read),
    named as stored with its specialty, sorted - or nothing. Facts for the operator; never a command."""
    reading = _read(workspace_name)
    if not reading:
        return ''
    found = sorted((each.name, each.category.name) for each in models.Workspace.objects.select_related('category')
                   if _read(each.name) == reading)
    return (' Named alike: ' + ', '.join(f'{name!r} ({specialty})' for name, specialty in found) + '.') if found else ''


def _new_name_problem(workspace_name: str, slug: str, category) -> str:
    """Why a NEW workspace could not take this name, as facts with no command (refutation N6-1-1, N6-1-2) - or nothing.
    The rules (owner direction 2026-11-22, D390): it has a name; it does not name another specialty, read by its letters
    and digits with case aside, so the specialty's slug and spelling variants count (refutation N1-2-2, N2-2-1, N7-1-1:
    --specialty left out); and no workspace of another specialty has exactly this name, so a check that knows a workspace by its exact name - walk --workspace and verify_login
    compare it exactly - knows its specialty too (refutation N1-2-1). Nothing else is ruled: a name is stored as given,
    and names that differ in case or spacing are different names, as they always were."""
    if not workspace_name.split():
        return 'A new workspace needs a name.'
    reading = _read(workspace_name)
    for other, (other_name, _) in SPECIALTIES.items():
        if other != slug and _read(other_name) == reading:
            return f'{workspace_name!r} names the {other_name} specialty, and this run is for {category.name}.'
    # REPAIR-1, TEN-1: another specialty's name or a part of it, held as whole words, names that specialty - unless
    # the name holds one of its own specialty's names too. REPAIR-2, L4: the console's own function
    # (console.specialty_named), so the two read a name alike - accents and case included; imported here, as the
    # console imports this module
    from studio import console
    own_name = SPECIALTIES[slug][0] if slug in SPECIALTIES else category.name
    named = console.specialty_named(workspace_name, slug, own_name)
    if named:
        return f'{workspace_name!r} names the {named} specialty, and this run is for {category.name}.'
    same = sorted(each.category.name for each in models.Workspace.objects.filter(name=workspace_name)
                  .exclude(category=category).select_related('category'))
    if same:
        return f'The {same[0]} workspace {workspace_name!r} has this name, and this run is for {category.name}.'
    return ''


def _check_new_name(workspace_name: str, slug: str, category) -> None:
    problem = _new_name_problem(workspace_name, slug, category)
    if problem:
        # with the workspaces named alike, so acting on the facts never meets a workspace no refusal named (N7-1-4)
        raise CommandError(problem + _named_alike(workspace_name))


def _password(path):
    data = Path(path).read_text(encoding='utf-8').strip()
    if not data:
        raise CommandError(f'Password file is empty: {path}')
    return data


class Command(BaseCommand):
    help = ('Provision a specialty workspace (Gastroenterology unless --specialty names another) with an owner and '
            '(optionally) an automated review agent account and a human reviewer account.')

    def add_arguments(self, parser):
        parser.add_argument('--specialty', choices=sorted(SPECIALTIES), default=CATEGORY_SLUG)
        parser.add_argument('--workspace-name', default=None, help="the workspace's name (default: the specialty's name)")
        parser.add_argument('--owner-username', default='')
        parser.add_argument('--owner-display-name', default='')
        parser.add_argument('--owner-password-file', default='')
        parser.add_argument('--agent-username', default='')
        parser.add_argument('--agent-display-name', default='CPT Studio review agent')
        parser.add_argument('--agent-password-file', default='')
        parser.add_argument('--reviewer-username', default='')
        parser.add_argument('--reviewer-display-name', default='')
        parser.add_argument('--reviewer-password-file', default='')
        parser.add_argument('--reset-passwords', action='store_true')
        parser.add_argument('--require-password-change', action='store_true',
                            help='each person whose password this run sets must choose a new one at the first sign-in')
        parser.add_argument('--by', default='', help='who runs this (a person\'s name; default: the login the '
                                                     'environment names, else the uid)')

    @transaction.atomic
    def handle(self, *args, **options):
        if not options['owner_username'] and not options['reviewer_username']:
            raise CommandError('--owner-username is required (or --reviewer-username to add a reviewer to the existing '
                               'workspace).')
        if options['owner_username'] and not options['owner_password_file']:
            raise CommandError('--owner-password-file is required with --owner-username.')
        if options['reviewer_username'] and not options['reviewer_password_file']:
            raise CommandError('--reviewer-password-file is required with --reviewer-username.')
        slug = options['specialty']
        name, profiles_version = SPECIALTIES[slug]
        # an explicit name is taken as given, '' included (refutation N5-1-5)
        workspace_name = name if options['workspace_name'] is None else options['workspace_name']
        # first, before any read: two runs at once cannot both pass the name rules and both create (refutation N5-1-4);
        # released when this run commits or fails
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_xact_lock(%s)', [PROVISION_LOCK])
        for flag in ('owner_username', 'agent_username', 'reviewer_username'):
            why = operator.operator_account_reason(options[flag]) if options[flag] else ''
            if why:
                raise CommandError(f'Account {options[flag]} is a CPT Studio operator account ({why}): provisioning '
                                   f'never makes an operator a member of a practice or sets its password; nothing was '
                                   f'changed.')
        category, _ = models.Category.objects.get_or_create(
            slug=slug, defaults={'name': name, 'profiles_version': profiles_version})
        if category.profiles_version != profiles_version:
            category.profiles_version = profiles_version
            category.save(update_fields=['profiles_version'])
        # an existing workspace is found by its name exactly as stored, as before; the rules below apply only when a
        # workspace is made, so an installation's existing names keep working as they did (refutation N4-1-1..3)
        workspace = models.Workspace.objects.filter(category=category, name=workspace_name).first()
        made = workspace is None
        if made:
            if not options['owner_username']:
                # adding accounts never makes a workspace. Main's instruction stands where it holds and nothing is
                # named alike - a run with the owner would make this workspace; otherwise the refusal states the facts
                # (the rule that run would meet, and the workspaces of any specialty whose names read the same, as
                # stored) and gives no command (refutation N1-2-2, N5-1-1, N6-1-2, N7-1-2)
                problem, alike = _new_name_problem(workspace_name, slug, category), _named_alike(workspace_name)
                if not problem and not alike:
                    raise CommandError(f'No workspace named {workspace_name!r} exists; provision it with its owner '
                                       f'first.')
                raise CommandError(f'No {category.name} workspace is named exactly {workspace_name!r}.'
                                   + (f' {problem}' if problem else '') + alike)
            _check_new_name(workspace_name, slug, category)
            workspace = models.Workspace.objects.create(category=category, name=workspace_name)
        by = by_label(options['by'])
        accounts, lines = [], []
        if options['owner_username']:
            accounts.append((options['owner_username'], options['owner_display_name'], options['owner_password_file'],
                             models.User.HUMAN, models.Membership.OWNER))
        if options['agent_username']:
            if not options['agent_password_file']:
                raise CommandError('--agent-password-file is required with --agent-username.')
            accounts.append((options['agent_username'], options['agent_display_name'], options['agent_password_file'],
                             models.User.AGENT, models.Membership.REVIEWER))
        if options['reviewer_username']:
            accounts.append((options['reviewer_username'], options['reviewer_display_name'],
                             options['reviewer_password_file'], models.User.HUMAN, models.Membership.REVIEWER))
        for username, display, password_file, kind, role in accounts:
            # the row is locked, so two runs at once cannot both pass the one-workspace check (refutation N1-2-3); FOR NO
            # KEY UPDATE, as the session store's lock_accounts takes an account (repair round 3, s3: a plain FOR UPDATE
            # blocks a foreign key's KEY SHARE on the account, so an owner's access off - which records the owner as its
            # actor - deadlocked with a re-provisioning that changes that owner's membership); two runs still exclude
            # each other
            user = models.User.objects.select_for_update(no_key=True).filter(username=username).first()
            created = user is None
            if created:
                user = models.User(username=username, actor_kind=kind, display_name=display or username)
            elif user.actor_kind != kind:
                raise CommandError(f'Account {username} exists with a different actor kind.')
            elif not models.Membership.objects.filter(user=user, workspace=workspace, active=True).exists():
                # refused only when it would ADD the account to a second workspace: an account an earlier installation
                # made a member of several keeps working where it is (a password rotation; refutation N5-1-6); the
                # refusal names where it serves and gives no command (refutation N6-1-1)
                serves = sorted((each.workspace.category.name, each.workspace.name) for each in
                                models.Membership.objects.filter(user=user, active=True).exclude(workspace=workspace)
                                .select_related('workspace__category'))
                if serves:
                    # with the workspace this run is for, so a stray character in the name shows (refutation N7-1-5)
                    raise CommandError(f'Account {username} already serves ' + ', '.join(
                        f'the {specialty} workspace {name!r}' for specialty, name in serves)
                        + f'; this run is for the {category.name} workspace {workspace.name!r}'
                        + (' (new)' if made else '') + '; one login serves one workspace until a workspace switcher '
                        'exists (D390).')
            flagged = False
            if created or options['reset_passwords']:
                password = _password(password_file)
                validate_password(password, user)
                user.set_password(password)
                if options['require_password_change'] and kind == models.User.HUMAN:
                    user.password_change_required_at, flagged = timezone.now(), True
            user.save()
            membership, new_membership = models.Membership.objects.get_or_create(user=user, workspace=workspace,
                                                                                 defaults={'role': role})
            role_before = None if new_membership else membership.role
            if membership.role == models.Membership.OWNER and role != models.Membership.OWNER:
                raise CommandError(f'Account {username} is this workspace\'s owner; provisioning never demotes an owner.')
            if membership.role != role or not membership.active:
                membership.role, membership.active = role, True
                membership.save(update_fields=['role', 'active'])
            audit.record(workspace, 'account.provisioned', actor=None, username=username, actor_kind=kind,
                         role=role, created=created, by=by, role_before=role_before,
                         password_change_required=flagged)
            lines.append(f'{"created" if created else "kept"} {kind} account {username} ({role})')
        # written once every account has passed: a refused run prints no account it rolled back (refutation N7-1-6)
        for line in lines:
            self.stdout.write(line)
        self.stdout.write(f'workspace {workspace.pk} ({workspace.name}, {category.slug}) '
                          f'{"created" if made else "existing"}')
