# CPT Studio — release 4.7: the owner's AI check of quotes on pages with no text layer, and the speed changes that cannot touch accuracy — 2026-12-18

Recorded by the receiving session (b2984a7a) per AGENTS.md, in the first commit of `feat/cpt-r47-quote-check-20261218`,
before any code. Built beside release 4.6 (`feat/cpt-r46-quote-check-20261218`, rulings
`2026-12-18-cpt-studio-release-4-6.md`) and merged onto it once 4.6 is on main. The working record is the lead's decision
log (D1070-D1084) and the build plan `BUILD-PLAN-r46` (its section 3 is this release's). Every document named here is
synthetic.

## The owner's messages, verbatim (2026-12-17 and 18)

> buse AI

> for speeding do the accuracy no risk make sure there is none accuracy risk pls and report mea s well

> i select the no accuracy way risk ok lsit me the jobs now

> ok back to jobs if you want to run or doing multi tasking you can run tho speed is really important for me

## Rulings

**R47-1 — scope.** One Fable second reading, per coding round, of the quotes that come from pages without a text layer
(the owner's D1071, his standing D568). Codes, units, modifiers and evidence never change.

**R47-2 — Fable decides, code plumbs (D568).** The check's request carries server data, the coding review's own quotes
and their pages, and nothing else: no code, line, status, reason, practice, member, date or insurance. No code reads
the reply's prose or the document's text; code reads ids and the four answer words only (on the page as written, on
the page in other words, not on the page, unreadable).

**R47-3 — which lines.** A line is checked when it is uncited, the page check ran, every quote names a page of the
file, and every such page is a picture or drawn text (`pagecheck.NO_TEXT_KINDS`); one predicate, read by the step and
by every surface.

**R47-4 — fail closed, only toward a person.** A ready line in the check moves to needs_review unless every one of its
quotes was read on its page (a refused, failed, unknown, unread or capped reading holds it too); no other status
changes, no code changes, and the round is never failed, cancelled or queued again because of the check (D390 (c)).
"In other words" counts as on the page.

**R47-5 — accounting.** Its own purpose, `quote_check`; gated by the document's ceiling at its own send, counted on the
Spending page, audited like every send; it never counts against a later coder send.

**R47-6 — words.** "A second reading of the page image" names the check; it is never called a match with the file
(release 4.6's R46-6 holds).

**R47-7 — the switch.** `QUOTE_CHECK`, off or on, default off so every pin holds on every head; the installer writes on;
its effort defaults to the coding effort.

**R47-8 — speed without accuracy risk (the owner's D1079 and D1082).** (a) The coder's and checker's instructions and
the document are cached by the API (cache marks only): with the marks removed, every request is byte-identical to the
release before, so the model receives the same tokens; (b) the first reading starts beside the specialty check: its
request is byte-identical, it only starts earlier, and a document the check stops never shows it. Each is proved
before it ships - byte-identity tests of every request, and paid runs of the frozen-key probes with and without the
change, both exact - and reported to the owner with measured times. The reasoning level stays as it is; the answered
round is NOT given the first round's notes (D1082).

**R47-9 — no migration; paid evidence early (D971).**

## Correction, 2026-12-20 — R47-8 does not ship in release 4.7 (the lead's D1092; appended at the release merge, D1159's R47ID-3)

R47-8 above stays word for word as it was ruled on 2026-12-18; it is corrected here, never rewritten. Neither of
its two speed changes ships in release 4.7:

- **(a) the cache marks: NOT shipped, reverted.** A cache mark alone cannot share a prefix within a round: each
  send type's system text comes before the marked document, so the reader, the checker and the quote check would
  each write their own cache entry (+25% on that input), and a hit needs the same send type on the same document
  within five minutes. Sharing one would mean moving the instructions out of the system text - a change in what
  the model reads, so not free of accuracy risk. Reverted in 4.7's repair round 1 (00af2a1a; the lead's D1095):
  no CPT Studio request carries a cache mark.
- **(b) the first reading beside the specialty check: NOT built.** It would create states and refusals that do not
  exist today (a dead worker with the early read in flight fails the round UNKNOWN instead of a free Resume; a
  stopped document's unknown early read refuses Code it with RECONCILE_FIRST), and it needs its own thread and
  connection, for about 20 seconds a document.

What R47-8 says beside them holds in 4.7 as ruled: the reasoning level stays as it is, and the answered round is
not given the first round's notes (D1082). Neither change would have given the owner speed, so the speed question
went to him separately (D1092: Anthropic's fast mode - money and a product trade, his decision); release 4.7
builds nothing for it.
