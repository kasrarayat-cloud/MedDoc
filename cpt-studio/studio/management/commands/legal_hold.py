"""Set or release a practice's legal hold (studio.legal_hold); the console's page of the practice shows it.

    manage.py legal_hold --workspace-id <uuid> --hold on|off --reason-file <path> --by <person>

Run only through the installer, as `--phase manage --command legal-hold` (ops/install.py), a ruled act under its
committed declaration. It writes one append-only LegalHold row - the person who ran it (--by, never a role) and the
sha256 of the reason file's bytes; the reason itself stays with the act - and one SecurityEvent legal_hold.set with ids
only. Setting what already stands is refused, so every row is a change. A closed practice can be held: its data is what
a disposal would destroy next.
"""
import hashlib
import uuid
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from studio import legal_hold, security_events
from studio.models import LegalHold, Workspace

from .grant_operator import named_person, reason_from

HOLD_VALUES = ('on', 'off')


class Command(BaseCommand):
    help = ('Set (--hold on) or release (--hold off) a practice\'s legal hold: while it stands, nothing of the '
            'practice is deleted.')

    def add_arguments(self, parser):
        parser.add_argument('--workspace-id', required=True, help='the practice (a UUID)')
        parser.add_argument('--hold', required=True, choices=HOLD_VALUES)
        parser.add_argument('--reason-file', required=True)
        parser.add_argument('--by', required=True, help='the named person who records the act (never a role)')

    def handle(self, *args, **options):
        by = named_person(options['by'])
        reason_from(options['reason_file'])  # an empty, unreadable or unstorable reason is refused before anything
        try:
            workspace_id = uuid.UUID(options['workspace_id'])
        except ValueError:
            raise CommandError('--workspace-id must be a UUID; nothing was recorded.')
        on = options['hold'] == 'on'
        with transaction.atomic():
            legal_hold.lock_for_setting()  # waits for the deletions under way, so what is said below is true when said
            if Workspace.objects.select_for_update().filter(pk=workspace_id).first() is None:
                raise CommandError(f'No practice has the id {workspace_id}; nothing was recorded.')
            if legal_hold.is_held(workspace_id) == on:
                raise CommandError(f'Practice {workspace_id} is {"already" if on else "not"} under a legal hold; '
                                   'nothing was recorded.')
            row = LegalHold.objects.create(
                workspace_id=workspace_id, on=on, by=by,
                reason_sha256=hashlib.sha256(Path(options['reason_file']).read_bytes()).hexdigest())
            security_events.record('legal_hold.set', actor_label=by, workspace_id=workspace_id, hold=options['hold'],
                                   row=row.pk)
        self.stdout.write(f'Legal hold of practice {workspace_id}: {options["hold"]} (row {row.pk}). '
                          + ('Nothing of it is deleted until it is released.' if on else
                             'What came due meanwhile is deleted at the next sweep.'))
