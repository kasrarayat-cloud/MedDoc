"""Settle one Dictation run whose outcome is not known (SPEC 3.4 "Reconcile", DS-D-12; V1-D-10; lane W). Run through the
installer's `--phase manage --command dictation-reconcile`, as a ruled act.

    manage.py dictation_reconcile --run-id <uuid> --reason-file <path> --by <person>

An `unknown` speech or note run blocks every new send of its dictation until an operator has looked (of a recorded visit
none: its doctor may try again): this records who (--by, a person's name, never a role), when, and what they found (the
note, read from the reason file, never argv; at least 12 characters), with an audit row `dictation.reconciled` (ids only).
It sends and queues nothing, and gives nothing of the limit back: the run counts at its worst case, before and after. It
writes no VendorCopyDeletionDone row and leaves every no_id row as it is (a copy no id names stays counted). A run that is
not an unreconciled unknown run is refused and nothing is recorded.
"""
import uuid

from django.core.management.base import BaseCommand, CommandError

from dictation import jobs
from studio.management.commands.grant_operator import named_person, reason_from


class Command(BaseCommand):
    help = ('Record an operator\'s settling of a Dictation run whose outcome is not known; the note is read from a file '
            'and the person who records it is required.')

    def add_arguments(self, parser):
        parser.add_argument('--run-id', required=True)
        parser.add_argument('--reason-file', required=True)
        parser.add_argument('--by', required=True, help='the named person who records the reconcile (never a role)')

    def handle(self, *args, **options):
        try:
            run_id = uuid.UUID(options['run_id'])
        except ValueError:
            raise CommandError('--run-id is not a UUID; nothing was recorded.') from None
        by = named_person(options['by'])
        note = reason_from(options['reason_file'])
        try:
            run = jobs.reconcile(run_id, by=by, note=note)
        except jobs.Refused as exc:
            raise CommandError(f'{exc} Nothing was recorded.')
        if run is None:
            raise CommandError(f'Run {run_id} is not a run whose outcome is unknown and unreconciled; nothing was '
                               'recorded.')
        self.stdout.write(f'Reconciled run {run.pk} of dictation {run.dictation_id}.')
