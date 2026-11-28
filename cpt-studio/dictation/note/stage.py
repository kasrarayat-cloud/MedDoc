"""The write_note stage (lane T owns this module; BUILD-PLAN 2.2; SPEC 3.6; DS-22).

write_note(job, *, now) is called by lane W's loop for a claimed write_note DictationJob: the ceiling through
dictation.jobs (speech and notes together), the run reserved before any send and marked sending under the dictation's
lock, sent once, settled; on success the answer read by lane N's read_answer and stored as a NoteDraft. Returns the
outcome lane W's loop settles the job with.

Contract stub from lane F's first commit: raises NotImplementedError until lane T replaces its body.
"""


def write_note(job, *, now):
    """Run one write_note job at ``now`` (an injected aware datetime); the outcome for lane W's loop."""
    raise NotImplementedError('lane T')
