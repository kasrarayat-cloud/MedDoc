# CPT Studio: the console says in time that a file of codes runs out (2026-12-27)

**Recorded, the session's.** The need: CMS ends its files every quarter, and a document dated after a file's last day is
checked without what that file says; the yearly sheet of procedure codes ends with its year (CY-7). The unit limits, the
modifiers and the drug and supply codes installed end on March 31, 2027, and nothing in the app would have said so: it
was found by looking. The ICD-10-CM lists have had such a warning since release 3 (D-X-50).

**TW-1. What is watched.** Each kind of CMS file a coding round reads by its date of service, by the last day its
installed files reach without a gap - so every kind but the fee schedule, which no round reads -, and the yearly sheet,
by the last day of its newest year. The daily maintenance writes these last days into its record, after what it wrote
before. The front page of the operator's console reads that record, and no table.

**TW-2. When it warns, and of what.** From 30 days before a kind's last day (CMS posts a quarter's files about a month
before the quarter begins), from 60 days before the sheet's year ends (the next one is begun in November), and after
that day until the one that follows is installed. In plain words: which files, their last day and how far off it is,
what a document dated later is checked without - of the drug and supply codes the old list goes on being read -, and
what to install, a file of CMS by its quarter. With nothing to warn of, one sentence with the day all of them reach. A
kind of which nothing is installed, or nothing that has begun, is no warning.

**TW-3. Nothing hangs on it.** It reads no document and decides nothing: no round, no request, no hold and no page of a
practice is another for it. Of a quarter left out between two installed ones it warns until the later one begins, not
after, and it does not look for a file CMS has since put in another's place. Left out of the change: a question the
practice answered is told to the next round with its own line breaks, so a second line of it can read as the answer.
Written on one line where the request is made (`studio/fable/prompts.py`), a round begun before whose first read is paid
would no longer build the request that was sent, would fail with nothing sent, and a Retry would pay that read again.
The place for it is what a new round is made with (`studio/jobs.py`, `context_snapshot` with `same_context`). (Done there
with the date of service that the first two reads give, `2026-12-27-cpt-studio-date-by-agents.md`: a question goes into a
new round on one line, the practice's own words as typed; `tests/test_answers_api.py` holds it.)
