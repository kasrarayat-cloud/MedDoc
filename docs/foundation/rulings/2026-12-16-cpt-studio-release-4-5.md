# CPT Studio — release 4.5: Dictation's trimmed and bolded table cells, and CPT page warnings — 2026-12-16

Recorded by the receiving session (b2984a7a) per AGENTS.md, in the first docs commit of release 4.5's first pull
request. Release 4.5 is two branches installed together as one revision: `feat/r45-dict-cells-20261216` (Dictation)
and `feat/r45-cpt-page-warn-20261216` (CPT page warnings). This file records the decisions both rest on; the full
working record is the lead's decision log, entries D950-D996. Every made-up document named here was synthetic.

## The owner's messages, verbatim

2026-12-16 (D959), on paid tests:

> dont worry about costs for paid test do it and also give me the overall liek what we have to about make? briefly

2026-12-16 (D971), on refutation against real tests:

> also dont stuck on refute testig on backend make sure u do padi test as well so we can make sure everything isw0rking
> instead of simulatin background time is and if your budget on api test is done use the api main it has 258$ but dont
> use like a crazy one tho

2026-12-16 (D960), on scope and licences:

> so this uplaods san would cover all the the medical category ? and also what about the anstesia? dont worry about any
> ama licnse or hippa contreact just make sure everythign works well on good accuracy at the relaese time i will swap
> all the hippa and ama liscne

## Dictation (the owner's Fable advisor's answers, read as evidence and checked against the code: D957, D958)

1. **The trim.** A dictated cell or sentence loses only the marks `,` `;` `:` `.` at the very end of the whole item,
   repeated; never at the start or inside, never any other character. Done once, where the signed text is made, so
   the page, the PDF, the Word file and the billing text agree. A sentence then gets its one period as before.
   Typed text prints as typed.
2. **Bold value marks.** Cells stay whole runs of the doctor's words (no word moves, nothing is set aside). The writer
   also points to the run that states each value's finding; it prints bold only where the table check's own reading
   names the same run, inside its own cell. A missing, invalid or disagreeing mark prints the cell as before and never
   raises an item. The mark is part of what is signed; the billing text carries none. A limiter said in another cell
   than its value leaves that value plain (D994). A side said on its own is bold with a heavier rule above its row.
3. **Measured** (made-up dictations, paid): 38 documents, 0 FAIL, bold on 521 of 542 value cells, no limiter ever
   outside the bold (D989); the cross-cell rule held on its own document (D996). Known cost: the bigger answer form
   brings more empty first answers (13 of 38), each recovered by the existing text-form re-send; the answer-form
   improvement is the next Dictation step, before real patients (D989).

## CPT page warnings (the lead's decisions D956, D967, D975, D983, D988, D991, D995)

1. Paid made-up probes (20 documents, D966-D975) showed the coder reads picture-only, faint, skewed, sideways,
   photographed, hand-marked and small-print pages correctly, but a picture-only page's quotes can never be verified
   by the API's citations. So release 4.5 tells the reviewer, by code and with no AI call: a per-page check in the
   worker's coding stage (pictures of pages, hidden text behind a picture, low resolution, sideways, form fields) and
   a per-line note on every code or diagnosis whose quotes the coding service did not locate in the file.
2. **Governing principle (D983):** the warning exists so a reviewer is never told "checked" about quotes that were
   not checked; every ambiguity resolves to a soft warning, never to an all-clear.
3. **Stored reports stay as made (D980, D991, D992):** no PDF made under release 4.4 goes stale or is made again
   because of the page check; the per-line note lives on the page and in the API, and the PDF keeps its own
   "not checked against the document" label.
4. **Known limits, told:** the per-page rules are heuristics; a quote cited from a hidden text layer that the
   hidden-text rule misses gets no note (D995); see the API and architecture documents for the full list.
5. **On hold (D975):** the reading changes once planned for 4.6 (written-out table rows, a blind second read of rows,
   larger page pictures, a printed-code field, "cannot read" to the uploader), until a real document fails.

## Order of releases (D964, D975)

Release 4.5 is this file's two parts. Anesthesia is the next release: researched by Fable on the internet, every fact
re-opened at its source by a second agent (D961: 264 facts, 29 left unverified, mostly AMA and ASA material behind
paywalls).
