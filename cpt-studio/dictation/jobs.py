"""The money and send discipline of Dictation's runs, shared by speech and notes (lane W owns this module; BUILD-PLAN
2.2; SPEC 3.4's send discipline copied from studio/jobs.py `_send`, never edited there; DS-19, DS-20; V1-D-22).

Lane T's write_note stage calls these too, so one ceiling covers a dictation's speech and note sends together.
- spent_usd(dictation): what the dictation's runs have cost (Decimal US dollars), a run of unknown cost at its reserve;
- reserve_run(dictation, purpose, worst): the DictationRun written `reserved` with its worst case, before any send;
- mark_sending(run): under the dictation's lock (select_for_update, as studio/jobs.py `_locked`), read again, then
  `sending` (V1-D-22: a Discard takes the same lock and is refused while a run is reserved or sending);
- settle(run, outcome): the outcome recorded in one transaction at the house's settle sites, with the no_id
  VendorCopyDeletion row where V1-D-22 asks for one (lane W is its only writer).

Contract stubs from lane F's first commit: each raises NotImplementedError until lane W replaces its body.
"""


def spent_usd(dictation):
    """The dictation's spend so far, speech and notes, in US dollars (Decimal)."""
    raise NotImplementedError('lane W')


def reserve_run(dictation, purpose, worst):
    """A new DictationRun of ``purpose`` ('transcribe' or 'write_note') reserved at ``worst`` (whole units of
    $0.00000001), before any network traffic; refused over DICTATION_CEILING_USD."""
    raise NotImplementedError('lane W')


def mark_sending(run):
    """``run`` marked sending under its dictation's lock, after reading the dictation again."""
    raise NotImplementedError('lane W')


def settle(run, outcome):
    """``run`` settled with ``outcome`` (lane W's outcome record) in one transaction."""
    raise NotImplementedError('lane W')
