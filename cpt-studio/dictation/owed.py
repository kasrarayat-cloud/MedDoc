"""What Dictation's real-patient release owes it, held inside Dictation (revision 5's V1-D-23; lane F).

OWED lists what must exist before Dictation takes a real patient. While settings.SYNTHETIC_ONLY is false and OWED is
not empty, dictation.access.on_for is false for every member, read at call time: a release that lifts the synthetic-only
constant without Dictation's real-patient work leaves Dictation dark (every Dictation URL answers as an unknown path,
the worker claims no dictation work) while CPT Studio runs on, and the sweeps keep deleting (they never ask on_for).
`manage.py dictation_access` names each item. Nothing here is a system check, so nothing stops CPT Studio's install or
worker. An item leaves this list only with the work that settles it, in a reviewed commit.

These are descriptions for the operator, compared with nothing: no product decision reads their words.
"""

OWED = (
    'stored files sealed (FILES_ENCRYPTION on, with its key on the server): each recording then has a key of its own, and '
    'deleting it is a cryptographic erase (V1-D-11)',
    'the accuracy harness and its re-run on the pinned model (DS-33)',
    'Zero Retention Mode seen to work on the vendor\'s enterprise account: every speech send asks for it once real '
    'patients are allowed, and what it answers for a copy to delete is not known (SPEC 6.7 item 3)',
    'a fresh second factor at signing (V1-D-11)',
    'the pre-roll and the post-roll settled from the pilot\'s counts (V1-D-12 (c), V1-D-24)',
    'how two notes of one session code moderate sedation once on a real claim (V1-D-26)',
)
