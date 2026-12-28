"""Seal the files and reports stored before files were sealed (F1; studio.sealing).

    manage.py seal_stored_files [--workspace-id <uuid>] [--write --by <person> [--limit <files>]]

Without --write it reads every stored file and counts: nothing is written. With --write it seals the plain ones, one at a
time, so a run can be stopped and run again - by Ctrl-C or a stop signal, which leave the file under way as it was or
sealed, and end the command with 128 + the signal's number once the run's SecurityEvent is written (dispose.Stopped);
--limit bounds how many one run seals, and --by names the person who runs it, for that event. The output is counts, and
the ids of the rows whose file was left because its bytes are not the recorded ones, or it is missing, or it lies sealed
and no key opens it, or it cannot be read or sealed now: then the command answers an error. So it does where it left a
practice out whose file key is damaged; how many there are, and their ids, every run says but one that is stopped. It
is refused while FILES_ENCRYPTION is off. Run through the installer, as `--phase manage --command seal-stored-files`
(ops/install.py).
"""
import uuid

from django.core.management.base import BaseCommand, CommandError

from studio import sealing
from studio.models import Workspace

from .dispose import signal_status, stop_signals_raise
from .grant_operator import named_person

KINDS = {'original': 'originals', 'converted': 'converted PDFs', 'report': 'reports', 'segment': 'recording segments',
         'recording': 'recordings', 'note': 'signed files'}
ROWS = {'original': 'original', 'converted': 'converted PDF of round', 'report': 'report', 'segment': 'segment',
        'recording': 'recording of dictation', 'note': 'signed file'}
PROBLEMS = {sealing.CHANGED: 'not the recorded bytes', sealing.MISSING: 'missing',
            sealing.NO_KEY: 'no key opens it', sealing.FAILED: 'cannot be read or sealed now'}


class Command(BaseCommand):
    help = 'Count, or with --write seal, the files and reports that were stored before files were sealed.'

    def add_arguments(self, parser):
        parser.add_argument('--workspace-id', help='one practice (a UUID); default: every one')
        parser.add_argument('--write', action='store_true', help='seal the plain ones (default: only count)')
        parser.add_argument('--limit', type=int, help='seal at most this many files in this run')
        parser.add_argument('--by', help='--write: the named person who runs it (never a role)')

    def handle(self, *args, **options):
        write, limit, workspace_id = options['write'], options['limit'], None
        if limit is not None and (limit < 1 or not write):
            raise CommandError('--limit is a whole number, at least 1, and goes with --write.')
        by = named_person(options['by']) if write else ''
        if options['workspace_id']:
            try:
                workspace_id = uuid.UUID(options['workspace_id'])
            except ValueError:
                raise CommandError('--workspace-id must be a UUID; nothing was read.')
            if not Workspace.objects.filter(pk=workspace_id).exists():
                raise CommandError(f'No practice has the id {workspace_id}; nothing was read.')
        try:
            with stop_signals_raise():
                done = sealing.run(write=write, workspace_id=workspace_id, limit=limit, by=by)
        except sealing.NotNow as exc:
            raise CommandError(f'{exc} Nothing was changed.')
        except KeyboardInterrupt as exc:
            self.stderr.write('Stopped: what was sealed stays sealed, and nothing is lost. Run it again for the rest.')
            raise SystemExit(signal_status(exc)) from exc
        found = sealing.SEALED if write else sealing.PLAIN
        kinds = ', '.join(f'{label} {done.counts[kind, found]}' for kind, label in KINDS.items())
        self.stdout.write(f'{"Sealed now" if write else "Counted, nothing written. Still plain"}: {done.of(found)} '
                          f'({kinds}). Sealed already: {done.of(sealing.ALREADY)}. Left under a legal hold: '
                          f'{done.of(sealing.HELD)}.')
        if done.more:
            self.stdout.write(f'It stopped at its limit of {limit}: run it again for the rest.')
        left = []
        if done.damaged:
            self.stdout.write(f'The file keys of {len(done.damaged)} practice(s) are damaged in the database '
                              f'(studio_filekey): {", ".join(done.damaged)}. Nothing of theirs is counted or sealed, '
                              'and what is sealed already opens in no release, until those rows are put back from a '
                              'database backup; then run this again. The key-encryption key itself is right: it opens '
                              'every other practice\'s.')
            if workspace_id is None or str(workspace_id) in done.damaged:
                left.append('What is stored of a practice with a damaged file key was left out.')
        if done.problems:
            named = '; '.join(f'{ROWS[kind]} {pk}: {PROBLEMS[outcome]}' for outcome, kind, pk in done.problems)
            left.append(f'{len(done.problems)} stored file(s) were left as they are. {named}.')
        if left:
            raise CommandError(' '.join(left))
