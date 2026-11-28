"""Dictation Studio's note-writer harness (lane T, T3; DS-34 as revision 5 shrinks it; V1-D-13; REV5 section 5.4):
offline test scaffolding for the owner's paid pairs, tracked and never shipped (``ops`` is in deploy/.dockerignore).
Nothing here is product logic, and no module under dictation/ or studio/ imports it (tests hold that).

- driver.py: the pairs' driver. It builds each note's request with the product's own dictation.note.request, refuses to
  run without its committed criteria file (the sha256 the lead names, checked at start), refuses pair k+1 until pair
  k's read is recorded as passed, guards the cap (spend so far plus a pair's reserve before each pair, plus a note's
  before each single note), sends one note at a time through the product's LiveNoteWriter (the coder's key read by
  path at send time; only the lead runs it live), records every answer for free replay, and measures each note.
- test_driver.py: the driver's refusals and measures, on a fake writer and a synthetic criteria file.

This file makes ``eval_dictation`` a package, so the ops suite (``python -B -m unittest discover -s ops``) reaches
eval_dictation.test_driver.
"""
