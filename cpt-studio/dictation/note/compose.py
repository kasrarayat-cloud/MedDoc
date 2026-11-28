"""The composition of a note (lane N owns this module; BUILD-PLAN 2.2; SPEC 3.6 and 3.8; V1-D-19, V1-D-20).

- compose(dictation): the identity lines, the header lines (every [Edit] applied) and the body, from the typed form, the
  PrintName row, the draft, its edit log and its decisions; what lane R's renderers print and N12's sha256 covers;
- review_payload(dictation): everything the review screen draws (the list unfolded, each entry with its positions, its
  reason and its choices; the held sentences; every flag and gap; the fit mark; the lines as they print).

Contract stubs from lane F's first commit: each raises NotImplementedError until lane N replaces its body.
"""


def compose(dictation):
    """The note's composition (lane N's shape, which lane R prints)."""
    raise NotImplementedError('lane N')


def review_payload(dictation):
    """The detail read's review part (lane N's keys, recorded in lane A's contract file)."""
    raise NotImplementedError('lane N')
