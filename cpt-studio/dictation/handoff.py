"""The hand-off of a signed note to CPT Studio's coding (lane R owns this module; BUILD-PLAN 2.2; SPEC 3.9, DS-26;
V1-D-19; D-DB-15).

hand_off(...) is called by lane N's sign view inside its signing transaction: one studio.intake.create_encounter
(membership, user, a title with no typed field, service_date, insurance, the signed text, client_key = the signature's
UUID), whose own block nests as a savepoint, so the encounter, its revision, its audit row and its first coding round
commit with the signature or not at all; it returns the revision, whose pasted text equals ``text`` (N13).

Contract stub from lane F's first commit: raises NotImplementedError until lane R replaces its body.
"""


def hand_off(*, dictation, signature, text, membership, user, service_date, insurance):
    """The SourceRevision the signed ``text`` became (see the module)."""
    raise NotImplementedError('lane R')
