"""What Dictation's real-patient release owes it, held inside Dictation (revision 5's V1-D-23; lane F).

OWED lists what must exist before Dictation takes a real patient. While settings.SYNTHETIC_ONLY is false and OWED is
not empty, dictation.access.on_for is false for every member, read at call time: a release that lifts the synthetic-only
constant without Dictation's real-patient work leaves Dictation dark (every Dictation URL answers as an unknown path,
the worker claims no dictation work) while CPT Studio runs on, and the sweeps keep deleting (they never ask on_for).
`manage.py dictation_access` names each item. Nothing here is a system check, so nothing stops CPT Studio's install or
worker. An item leaves this list only with the work that settles it, in a reviewed commit.

VISIT lists what must exist, beside all of OWED, before a real patient's visit may be recorded whole (DA-21): until then
dictation.visit.open_now is false and only the doctor's own dictation is offered. The two gates of a live send
(speech.client.live_gate and agents.steps._allowed) refuse everything but synthetic patients today: a release that opens
them lets them ask open_now for a visit, as its start and each piece of its sound do.

These are descriptions for the operator, compared with nothing: no product decision reads their words.
"""

OWED = (
    'stored files sealed (FILES_ENCRYPTION on, with its key on the server): each recording then has a key of its own, and '
    'deleting it is a cryptographic erase (V1-D-11)',
    'the accuracy harness and its re-run on the pinned model (DS-33)',
    'Zero Retention Mode seen to work on the vendor\'s enterprise account: every speech send asks for it once real '
    'patients are allowed, and what it answers for a copy to delete is not known (SPEC 6.7 item 3)',
    'the pre-roll and the post-roll settled from the pilot\'s counts (V1-D-12 (c), V1-D-24)',
    'how two notes of one session code moderate sedation once on a real claim (V1-D-26)',
)

VISIT = (
    'a lawyer\'s look at the words a doctor says and confirms before a visit is recorded, and at the states\' own rules: '
    'therapy sessions need written consent in Illinois, Colorado, Maine and Rhode Island, and telling voices apart may be '
    'argued to be a voiceprint in Illinois',
    'how long the sound and the written-out conversation of a visit are kept, and whether the conversation may be opened '
    'after signing (every place that holds it: ARCHITECTURE.md, "A visit recorded whole"): today they follow the defaults '
    'set under D448, which the owner has not decided',
    'the copy at the speech company, never deleted there while DICTATION_VENDOR_DELETE is hold, and the thirty days at the '
    'company that writes the note',
    'a Discard while a step of the visit is under way',
    'what is recorded when somebody comes into the room later, and who asks them',
    'what the signed-in screen lying in the room opens to the others in it',
    'whether the sound and the conversation belong to the record a patient may ask for',
    'the size a disposal\'s ledger may have, the room on the disk and the hours of the speech plan, for the visits of a '
    'whole practice',
    'a visit tried on a real iPhone and on a real Android phone',
    'a visit through an interpreter, tried with people',
    'how well the voices are told apart and how accurate the notes are, measured with the live services in a real room',
)
