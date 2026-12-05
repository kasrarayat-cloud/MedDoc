"""Read or release the holds of one of Dictation's vendor accounts (SPEC 3.4 "Holds per vendor account", DS-D-11; V1-D-10;
lane W). Run through the installer's `--phase manage --command dictation-hold`, as a ruled act.

    manage.py dictation_hold --account elevenlabs|anthropic
    manage.py dictation_hold --account elevenlabs|anthropic --release --reason-file <path> --by <person>

Without --release it changes nothing and prints the account's standing holds (ids, reasons, statuses, times). With
--release every standing hold of the account gets a DictationHoldRelease naming the person (--by, required, a person's
name, never a role) and the note read from the reason file (never argv; at least 12 characters), and one SecurityEvent
`dictation.holds_released` (the account and the count) is written. A speech hold stops speech sends only, an Anthropic
hold note sends only. Nothing is sent, and no hold row is changed or deleted (they are append-only).
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dictation import jobs
from studio import security_events
from studio.management.commands.grant_operator import named_person, reason_from

ACCOUNTS = tuple(sorted(set(jobs.ACCOUNT_OF.values())))


class Command(BaseCommand):
    help = ('Print, or release with --release, the standing holds of one of Dictation\'s vendor accounts; a release '
            'reads its note from a file and names the person who records it.')

    def add_arguments(self, parser):
        parser.add_argument('--account', required=True, choices=ACCOUNTS)
        parser.add_argument('--release', action='store_true')
        parser.add_argument('--reason-file')
        parser.add_argument('--by', help='--release: the named person who records the release (never a role)')

    def handle(self, *args, **options):
        account = options['account']
        if not options['release']:
            if options['reason_file'] or options['by']:
                raise CommandError('--reason-file and --by belong to --release; nothing was changed.')
            holds = list(jobs.standing_holds(account))
            self.stdout.write(f'{len(holds)} standing hold{"s" if len(holds) != 1 else ""} of {account}.')
            for hold in holds:
                self.stdout.write(f'hold {hold.pk}: {hold.reason}, HTTP {hold.http_status}, run {hold.run_id}, '
                                  f'{hold.created_at.isoformat()}')
            return
        if not options['reason_file'] or not options['by']:
            raise CommandError('--release needs --reason-file and --by; nothing was released.')
        by = named_person(options['by'])
        note = reason_from(options['reason_file'])
        with transaction.atomic():
            try:
                released = jobs.release_holds(account, by=by, note=note)
            except jobs.Refused as exc:
                raise CommandError(f'{exc} Nothing was released.')
            security_events.record('dictation.holds_released', actor_label=by, account=account,
                                   released=len(released))
        self.stdout.write(f'Released {len(released)} hold{"s" if len(released) != 1 else ""} of {account}.')
