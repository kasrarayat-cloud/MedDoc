"""CPT Studio release 3's evaluation tools (FEATURES-SPEC R3-18, section 8; lane M): offline test scaffolding for the
paid program, tracked and never shipped (``ops`` is in deploy/.dockerignore). Nothing here is product logic: it never
holds, drops or rewrites a code (D358), and it never sends anything to a provider.

- quote_match.py: the viewer's rule for finding a quoted passage, held to testvectors/quote-match.json (the walk's
  tests read the same vectors), so the scorer's "located" cannot drift from the viewer's "found";
- export_round.py: run inside the synthetic test instance's container, it exports a document's rounds, runs, found
  answers and records for scoring; it refuses any database but the test instance's and the live ports;
- score.py: every kind of section 8.2 scored mechanically, except the two a reader records per row;
- key_check.py: the deterministic key validator (run inside the seal by the lead);
- leak_scan.py: the canaries and sealed ids across exports, records and logs, ids and counts out;
- report.py: each run priced by studio.fable.pricing.cost_usd from its raw usage and compared with the console's
  figure; time and throughput (8.3); the ceiling check's inputs (D-X-77);
- judge.py with acceptance-r3.json: PASS, FAIL, INVALID or INSUFFICIENT, as section 8.2 says;
- dev/: the DEV keys and documents (synthetic and exposed: never gate material, D-F-46);
- test_eval.py: the planted-error self-test, a per-kind mutant for every kind, and the tools' own tests.

This file makes ``eval`` a package, so the ops suite (``python -B -m unittest discover -s ops``, as CI's
scripts/ci/verify-cpt-studio.sh and the full-suite script run it) reaches eval.test_eval (decisions item 5, F15).
"""
