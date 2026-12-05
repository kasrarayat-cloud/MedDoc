import signal
import threading

from django.core.management.base import BaseCommand

from studio import billing, jobs
# The coder's sender and its SDK, loaded at the worker's start (release 2, R2-4): studio.jobs imports them only where a
# send needs them, so the web never loads them, and a release that cannot load them stops here, never at a document.
from studio.fable import client  # noqa: F401
# Dictation Studio's loop (DS-20, D-DB-19), and with it Dictation's speech sender (dictation.speech.transport, DS-18):
# started before the coder's loop and joined after it, whatever Dictation's switch says (its sweeps run while it is
# off; only its claims ask the switch). A dead dictation loop stops only itself, never this worker.
from dictation import worker as dictation_worker

# How long the command waits for the heartbeat thread to see that the worker is done (it looks every 0.1 s).
HEARTBEAT_JOIN_SECONDS = 5


class Command(BaseCommand):
    help = ('Run the CPT Studio worker - CPT_STUDIO_CONCURRENT_DOCUMENTS threads, each on its own database connection - '
            'until SIGTERM/SIGINT (each thread finishes its current job first).')

    def add_arguments(self, parser):
        parser.add_argument('--poll-seconds', type=float, default=1.0)
        parser.add_argument('--threads', type=int, default=None,
                            help='Worker threads (default: settings.CONCURRENT_DOCUMENTS).')
        parser.add_argument('--once', action='store_true', help='Process queued jobs until none are left, then exit.')

    def handle(self, *args, **options):
        stopping = threading.Event()

        def request_stop(signum, frame):
            stopping.set()

        signal.signal(signal.SIGTERM, request_stop)
        signal.signal(signal.SIGINT, request_stop)
        # One heartbeat for the process: it beats at once and then every jobs.HEARTBEAT_SECONDS from a thread of its
        # own until the worker's threads are done - never until the stop is asked for: a SIGTERM lets each thread finish
        # its current job, and a worker finishing one is busy, not gone. `--once` beats the same way while it drains.
        done = threading.Event()
        jobs.beat()
        heartbeat = jobs.start_heartbeat(done.is_set)
        dictation = []
        try:
            # release 4 (lane S0's hook; lane BC's body): billing's startup sweep - nothing read while billing is off;
            # it never raises
            billing.worker_start()
            if options['once']:
                jobs.mark_stale()
                jobs.drain(stopping.is_set, threads=options['threads'], poll_seconds=options['poll_seconds'])
                dictation_worker.drain(stopping.is_set)
                return
            # its threads end when the worker is told to stop, or when the coder's loop below has returned (done)
            dictation = dictation_worker.start(stopping, done=done)
            self.stdout.write('CPT Studio worker started.')
            jobs.work(stopping.is_set, poll_seconds=options['poll_seconds'], threads=options['threads'])
            self.stdout.write('CPT Studio worker stopped.')
        finally:
            done.set()
            heartbeat.join(timeout=HEARTBEAT_JOIN_SECONDS)
            for thread in dictation:
                thread.join()  # each finishes its current dictation job first, as the coder's threads do
