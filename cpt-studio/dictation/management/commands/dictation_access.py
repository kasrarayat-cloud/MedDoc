"""Switch Dictation Studio on or off for one practice (lane F; DS-4; SPEC 3.11; revision 5's V1-D-23).

    manage.py dictation_access --workspace-id <uuid> --access on|off --reason-file <path> --by <person>

Run only through the installer, as `--phase manage --command dictation-access` (ops/install.py), a ruled act under its
committed declaration. It writes one append-only DictationAccess row - the latest row of a practice decides, and
dictation.access.on_for reads it - recording the person who ran it (--by: a person's name, never a role, as
studio.management.commands.grant_operator.named_person reads it) and the sha256 of the reason file's bytes (the reason
itself stays with the act; it never enters the database), and one SecurityEvent dictation.access_set with ids only.

Refused, writing nothing: a practice that does not exist; --access on for a closed practice; an empty or unreadable
reason file; a --by that is missing or names a role. Any practice may be switched on, whatever its specialties: the
library holds documents for every one of them and any doctor may dictate any of them (dictation.library; D1304).
--access off is refused for nothing but a missing practice: switching a practice off is always allowed.

What it prints is ids, states and counts, and the items Dictation still owes its real-patient release
(dictation.owed.OWED, V1-D-23): while SYNTHETIC_ONLY is false and that list is not empty, Dictation stays dark for every
member whatever this row says. Those owed beside them for a visit recorded whole follow (dictation.owed.VISIT): until each
is settled no visit starts then. The global switch is reported through dictation.access.global_on, its one reader.
"""
import hashlib
import uuid
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dictation import access, owed
from dictation.models import DictationAccess
from studio import security_events
from studio.management.commands.grant_operator import named_person, reason_from
from studio.models import Workspace

ACCESS_VALUES = ('on', 'off')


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
        for items, owes, without in (
                (owed.OWED, 'Dictation still owes its real-patient release', 'Dictation stays dark for every member'),
                (owed.VISIT, 'Recording a whole visit still owes its real-patient release', 'no visit can be started')):
            if items:
                self.stdout.write(f'{owes} {len(items)} item(s)' + (
                    ':' if settings.SYNTHETIC_ONLY else
                    f', and SYNTHETIC_ONLY is off, so {without} until each is settled:'))
            for item in items:
                self.stdout.write(f'- {item}')
