"""Switch Dictation Studio on or off for one practice (lane F; DS-4; SPEC 3.11; revision 5's V1-D-23).

    manage.py dictation_access --workspace-id <uuid> --access on|off --reason-file <path> --by <person>

Run only through the installer, as `--phase manage --command dictation-access` (ops/install.py), a ruled act under its
committed declaration. It writes one append-only DictationAccess row - the latest row of a practice decides, and
dictation.access.on_for reads it - recording the person who ran it (--by: a person's name, never a role, as
studio.management.commands.grant_operator.named_person reads it) and the sha256 of the reason file's bytes (the reason
itself stays with the act; it never enters the database), and one SecurityEvent dictation.access_set with ids only.

Refused, writing nothing: a practice that does not exist; --access on for a closed practice, or for a practice whose
specialty has no template library (a folder dictation/library/<specialty>/ holding a released template file
'<id>@<version>.json'; gastroenterology first), the general set's folder dictation/library/general/ counting for every
specialty, since every category is offered it (D562; dictation.library.offered); an empty or unreadable reason file; a
--by that is missing or names a role.
--access off is refused for nothing but a missing practice: switching a practice off is always allowed.

What it prints is ids, states and counts, and the items Dictation still owes its real-patient release
(dictation.owed.OWED, V1-D-23): while SYNTHETIC_ONLY is false and that list is not empty, Dictation stays dark for every
member whatever this row says. The global switch is reported through dictation.access.global_on, its one reader.
"""
import hashlib
import re
import uuid
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dictation import access, owed
from dictation.library import GENERAL
from dictation.models import DictationAccess
from studio import security_events
from studio.management.commands.grant_operator import named_person, reason_from
from studio.models import Workspace

ACCESS_VALUES = ('on', 'off')
# A released template's file name in a specialty's folder (lane T's library: dictation/library/<specialty>/): its id,
# '@', its version, '.json'. A shape, compared with nothing else.
TEMPLATE_FILE_RE = re.compile(r'[a-z0-9][a-z0-9_.-]*@[0-9]+\.json')
SLUG_RE = re.compile(r'[a-z0-9][a-z0-9-]*')  # a specialty's slug as provisioning writes them: one plain folder name


def library_dir() -> Path:
    """Dictation's template library (lane T's data files), found from the app's own folder."""
    return Path(apps.get_app_config('dictation').path) / 'library'


def _holds_a_release(folder) -> bool:
    """Whether ``folder`` is a plain folder (no link) holding at least one released template file."""
    if not folder.is_dir() or folder.is_symlink():
        return False
    return any(TEMPLATE_FILE_RE.fullmatch(path.name) and path.is_file() for path in folder.iterdir())


def has_library(slug) -> bool:
    """Whether the specialty ``slug`` has a template library: its own folder, or the general set's, which every
    category is offered (D562), holds at least one released template file."""
    if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug):
        return False
    return _holds_a_release(library_dir() / slug) or _holds_a_release(library_dir() / GENERAL)


class Command(BaseCommand):
    help = ('Switch Dictation Studio on or off for one practice (one append-only row); the reason is read from a file '
            'and the person who runs it is required.')

    def add_arguments(self, parser):
        parser.add_argument('--workspace-id', required=True, help='the practice (a UUID)')
        parser.add_argument('--access', required=True, choices=ACCESS_VALUES)
        parser.add_argument('--reason-file', required=True)
        parser.add_argument('--by', required=True, help='the named person who records the act (never a role)')

    def handle(self, *args, **options):
        by = named_person(options['by'])
        try:
            reason_from(options['reason_file'])  # an empty, unreadable or unstorable reason is refused before anything
        except CommandError as refused:
            raise CommandError(f'{str(refused).rstrip(".")}; nothing was recorded.') from None
        try:
            data = Path(options['reason_file']).read_bytes()
        except OSError as exc:
            raise CommandError(f'The reason file cannot be read ({type(exc).__name__}); nothing was recorded.')
        try:
            workspace_id = uuid.UUID(str(options['workspace_id']))
        except ValueError:
            raise CommandError('--workspace-id must be a UUID; nothing was recorded.')
        on = options['access'] == 'on'
        with transaction.atomic():
            workspace = (Workspace.objects.select_for_update(of=('self',)).select_related('category')
                         .filter(pk=workspace_id).first())
            if workspace is None:
                raise CommandError(f'No practice has the id {workspace_id}; nothing was recorded.')
            if on and workspace.closed_at is not None:
                raise CommandError(f'Practice {workspace.pk} is closed: Dictation is not switched on for a closed '
                                   'practice; nothing was recorded.')
            if on and not any(has_library(slug) for slug in access.specialties(workspace)):  # DESIGN 9.3 (b)
                raise CommandError(f'Practice {workspace.pk} is of a specialty Dictation has no templates for yet; '
                                   'nothing was recorded.')
            previous = (DictationAccess.objects.filter(workspace=workspace).order_by('-id')
                        .values_list('on', flat=True).first())
            row = DictationAccess.objects.create(workspace=workspace, on=on, by=by,
                                                 reason_sha256=hashlib.sha256(data).hexdigest())
            security_events.record('dictation.access_set', actor_label=by, workspace_id=workspace.pk,
                                   access=options['access'], row=row.pk,
                                   previous='none' if previous is None else ('on' if previous else 'off'))
        was = 'no earlier row (off)' if previous is None else f'it was {"on" if previous else "off"}'
        self.stdout.write(f'Dictation for practice {workspace.pk}: {options["access"]} (row {row.pk}; {was}).')
        if not access.global_on():
            self.stdout.write('The global switch is off: no member uses Dictation until a reviewed release turns it on.')
        if owed.OWED:
            dark = not settings.SYNTHETIC_ONLY
            self.stdout.write(f'Dictation still owes its real-patient release {len(owed.OWED)} item(s)'
                              + (', and SYNTHETIC_ONLY is off, so Dictation stays dark for every member until each '
                                 'is settled:' if dark else ':'))
            for item in owed.OWED:
                self.stdout.write(f'- {item}')
