# CPT Studio — anesthesia: a sixth category, coded from the anesthesia record — 2026-12-17

Recorded by the receiving session (b2984a7a) per AGENTS.md, in the first commit of `feat/cpt-anesthesia-20261217`,
before any code. Anesthesia is the release after 4.5 (D975). The full working record is the lead's decision log
(D960, D961, D964, D975, D982, D987, D1052, D1053) and its build plan of 2026-12-16. Every document named here is
synthetic.

## The owner's message, verbatim

2026-12-16 (D960):

> so this uplaods san would cover all the the medical category ? and also what about the anstesia? dont worry about any
> ama licnse or hippa contreact just make sure everythign works well on good accuracy at the relaese time i will swap
> all the hippa and ama liscne

Read (D960, class a; he may override): build it. Anesthesia becomes its own category, for anesthesia providers'
claims (groups, nurse anesthetists), coded from the anesthesia record. Sedation given by the doctor doing the
procedure (99151-99153, G0500) stays with that procedure's category, where today's fields already fit. It ships when
its accuracy is good (accuracy before speed). D975 made it the release after 4.5.

## Rulings

**R1 — the second named exception.** Nothing on the coding path reads a workspace's category except the release-3
feature scope (D-F-55, `studio/features.py`), and D390 (b) forbids a specialty's own engine, code list, routing or
rule. The fields D960 asks for — start and stop times, minutes and segments, physical status, the provider's role,
the procedure the code was chosen from — cannot be produced without an anesthesia text. So anesthesia becomes the
second named exception: a round made in an anesthesia workspace with ICD-10 on is marked `anesthesia@1` when it is
made, and is sent the anesthesia reader and checker texts. Fable still codes every line. There is no code list,
per-code rule table or routing by code (`tests/test_no_rule_engine.py` stands). The five existing categories'
requests stay byte-identical: their request-identity pins do not move. A later change to the anesthesia texts makes
`anesthesia@2`.

**R2 — anesthesia practices stand alone.** An anesthesia practice is never mixed with another specialty: anesthesia
is not offered as an added specialty of another practice, and no specialty is added to an anesthesia practice.

**R3 — the settlements** (the build plan's section 1, each read against the code and the research dossier):

- (a) *Minutes, never units.* A line paid by anesthesia time carries its minutes in its anesthesia details and leaves
  CPT Studio's `units` null. A line with no time keeps its count.
- (b) *No time units.* Time units are neither computed nor shown: their length, like any payer's rule, is reference
  data, never code. Only minutes are shown.
- (c) *The reader is not told base units.* It lists every code it considered, the unchosen ones as not_supported. The
  checker, told CMS's base units for the listed codes, confirms the choice.
- (d) *Base units are Medicare facts.* They are told only beside a Medicare claim, as CMS publishes them.
- (e) *The first round always asks* who personally performed, directed or supervised the anesthesia, the most cases
  directed at once across all patients and payers, and whether every condition of medical direction was met. These
  are never read from the record, even when it seems to say. So an anesthesia document takes two coding rounds: the
  office's answer produces the answered round.
- (f) *No dollar facts.* Locality, qualifying-provider and participation status are not asked: CPT Studio shows no
  dollar amounts.
- (g) *Principles, not lists.* The dossier's per-code facts become principles in the instructions. The only facts
  are CMS rows keyed by the codes the reader listed.
- (h) *The category-scoped text* is the exception R1 records.
- (i) *The specialty check's anesthesia row is listed only to anesthesia practices*, with one overlap sentence: an
  anesthesia record, with the note of the procedure it was for, is anesthesia's work; a procedure note alone is the
  procedure's specialty's. The five live categories' checks are unchanged. Measured first (D987, on release 4.4's
  code): in a GI practice an anesthesia record alone stopped before coding as another specialty, and with its
  colonoscopy note as mixed.

**Holds never change a line.** Each validation hold — minutes against their segments, times in order, the date of
service, one primary time line per provider, an add-on's primary, two providers' minutes on one code, a ready time
line with no practice answer — moves a line to needs_review with a reason. It never changes, narrows or drops a code
Fable wrote (D390 (c)).

## Told to the owner — he may veto any of these

R1; anesthesia practices standing alone (R2); time units and payer rules later (R3 b, f); two coding rounds per
anesthesia document (R3 e). Told on 2026-12-17 (D1053).

## Left with the owner

At release time, his: the AMA CPT licence, the ASA's relative value guide (which would also give commercial base
units) and HIPAA. NCCI procedure-pair edits are not needed for this release. A certified anesthesia coder to check
the test answer keys is still open since D960; without one, an independent Fable coder checks them and the limit is
stated. Synthetic data only, until he lifts it.

## Clarification, 2026-12-17 (after step S1's refutation; appended, nothing above changed)

"With ICD-10 on" in R1 means the ICD-10 feature in force in the workspace: mode `on` or `checker`, the condition under
which a round already keeps the CMS facts (`studio/jobs.py`, `ICD10_MODES`). The installed value is `checker`
(`ops/install.py`), so it is the mode live anesthesia rounds will be made with. A round made with ICD-10 `off` is never
marked.
