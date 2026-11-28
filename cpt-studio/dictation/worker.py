"""Dictation's own loop in the worker process (lane W owns this module; BUILD-PLAN 2.2; SPEC 3.4, DS-20; D-DB-19).

- start(stopping): called by studio/management/commands/run_worker.py before the coder's jobs.work(...); starts
  CONCURRENT_DICTATIONS dictation threads and the loop that runs tick() and beats jobs.beat(name='dictation'); returns
  what run_worker joins. A dictation thread or the loop that dies stops only the dictation loop (D-DB-19).
- tick(now): one pass: dictation.sweeps.run(now) whatever the switch says; claims (which ask on_for) and the drain.

Contract stubs from lane F's first commit: each raises NotImplementedError until lane W replaces its body.
"""


def start(stopping):
    """Start the dictation loop; ``stopping`` is the worker's stop event. Returns the threads run_worker joins."""
    raise NotImplementedError('lane W')


def tick(now):
    """One pass of the loop at ``now`` (an injected aware datetime)."""
    raise NotImplementedError('lane W')
