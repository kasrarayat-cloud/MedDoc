# CPT Studio release 5.2 (e39a44bbe97e to 092e31de84f3): two libraries with a published fix, and a no-swap limit that survives a reload of the host, installed live on 2026-12-23

**Outcome.** Release 5.2 was installed on 2026-12-23 in its told window (01:10 to 02:30 UTC), under one declaration and through the
ruled-act door, each phase's receipt read before the next. CPT Studio reads PDFs with pypdf 7.4.2 (CVE-2026-150312) and has sqlparse
0.6.1 (CVE-2026-112307). Its page check and its date reading were repaired first for what pypdf 7 leaves out without an error: a page
nobody could look at is said to be unread, and two things drawn on one line no longer read as one date. The web, the worker and the
converter ask for their no-swap limit in the form a daemon-reload on the host does not lift
(docs/foundation/rulings/2026-12-22-cpt-studio-release-5-2.md, R52-1 to R52-6).

The blue/green switch went from 9150 to 9151 at 01:50:29Z (app's S3), with 1,247 samples of the site, every one 200. No coding model, prompt,
migration, reference row, page or provisioning moved, as declared. The post-check: exit 0 on every part, 0 unexpected differences. The live check: 77 of 77.
Billing stayed off, Dictation as release 5.1 left it.

The act proves which code and which libraries live runs. That nothing reads worse rests on the comparison made before it, on 8,097
test PDFs and on hand-made ones, never on a real document. None yet: a read-only reading of the live database at 2026-12-23T03:59:23Z counts 0 documents made since the switch and 0 jobs active. The first coding a person starts on release 5.2 is still to come.

## The revision, the declaration and the citations

- **The revision:** `092e31de84f3ada54b238f43632f6f0865da710e`, PR #1603's merge commit (2026-12-22, 23:05:27Z), its tree the head `5f799419c8a6`'s. On main at the revision, each on its first attempt: secrets-scan 51193579419, CI 51193579121 (23:36:15Z) and
  cpt-studio 51193579014 (01:25:10Z: 6,588 Django tests, 31 skipped, in 7,540 s). The pull request's own cpt-studio run 51187865792
  had passed on the same tree at 00:48:51Z.
- **The declaration:** docs/foundation/mutations/20261223-cpt-studio-release-5-2-install.md, commit `5df519ee6dc5` (01:09:01Z), PR
  #1605, merged 01:33:00Z as `2ca6df9d2fcc`: committed 33 min 4 s before the act's first phase, merged 9 min 5 s before it. The
  pull request's CI and secrets-scan had passed on the same tree.
- **The package:** its tests 19 of 19 (1,918 of 1,918 checks), its 264 breakages all caught, the rehearsal passed at the revision.
  Two reviewers who read a frozen copy found nothing that harms live; every point was answered before the package named its
  revision. The code had five reviewers of its own (D1298).

## The act, in order

| step | ended (UTC) | read |
|---|---|---|
| the reading against the Baseline | 01:42:00 | BASELINE PASS: 427 rows exactly, 40 coding rows as a finished coding moves them, one count that only grows, one that only falls and stood |
| preflight | 01:42:16 | exit 0 |
| image | 01:49:12 | exit 0, `sha256:a20be4f65154` |
| converter | 01:49:32 | exit 0, replaced and healthy |
| the free token count | 01:49:39 | `COUNTED: claude-opus-5-6 answers this key` |
| preflight again | 01:49:56 | exit 0 |
| pre-app | 01:50:03 | PRE-APP PASS: no job active, no run reserved, sending or unknown; both libraries read in the image |
| app | 02:00:56 | exit 0; S1 01:50:24, S3 01:50:29, S4 01:50:33; the old pair's drain ended at its 600 s bound (below) |
| verify | 02:01:17 | exit 0 |
| post-check | 02:01:34 | exit 0, 0 unexpected differences |
| live check | 02:01:41 | 77 of 77 |

From the image's start (01:48:21Z) to verify's end: 12 min 56 s, 10 minutes of them the drain, with the new pair already
serving. The stay-off ran from 01:05Z to the finish message at 02:02:38Z: 57 min 38 s, less than half of release 5.1's.

## Each declared line against what was read

- **Database deltas:** none declared. Read once: before the act 427 rows equal
  exactly; the 40 coding rows are a member's finished coding and the one count that moved is the dictation loop's own tick.
  After it, 0 unexpected differences.
- **The two libraries**, read in the web and in the worker: pypdf 7.4.2 and sqlparse 0.6.1, where release 5.1 has 6.21.4 and 0.6.0.
- **The no-swap limit:** memory and memory + swap in bytes: the web 1,073,741,824 and 1,073,741,825, the worker 2,684,354,560 and
  2,684,354,561, the converter 1,610,612,736 and 1,610,612,737; swap.max 0 in each one's own cgroup and MemorySwapMax=1 in each unit,
  read by the post-check (its log is listed below). The database has had the same form since its own act of 2026-12-22, 20:06:05Z. That the
  three outlive a real daemon-reload is still to be seen at the host's next one.
- **The static files, the templates and the client build:** none moves, read in the served page.
- **The nine coding models**, in app's receipt, the web and the worker, each once, as release 5.1 left them:
  `CPT_STUDIO_MODEL_READER`, `CPT_STUDIO_MODEL_CHECKER`, `CPT_STUDIO_MODEL_QUOTE_CHECK`, `CPT_STUDIO_MODEL_SPECIALTY`, `CPT_STUDIO_MODEL_ANESTHESIA`, `CPT_STUDIO_MODEL_ANSWERED` are `claude-opus-5-6`;
  `CPT_STUDIO_CODER_MODEL`, `CPT_STUDIO_MODEL_ANSWER`, `CPT_STUDIO_MODEL_DATE` are `claude-fable-5-2`.
- **Declared unmoved:** the seven feature settings; 8 documents at once and the 25-dollar ceiling; the worker's 2,560 MB; billing off; Dictation's settings and modes; every workspace's switch row; the clinical counts; the database container; the
  client build, so no open page was told to reload; the ingress (quillmd-cpt the revision's stage for 9151) and the co-tenants.

## The documents coded before the install

245 uploads, 156 of them coded, in 196 coding rounds; 30 rounds hold a page check (app's receipt and the post-check).

Their codes, statuses, answers, page checks and decisions did not move, and nothing was sent again: a page check that stands is not made anew.

## The access report (S3 + 1 h)

windows (act, app's receipt app-20261223T020053190625Z.json: S1 2026-12-23T01:50:24Z, S3 2026-12-23T01:50:29Z, the availability record to 2026-12-23T02:00:47Z): the hour before 2026-12-23T00:50:24Z .. 2026-12-23T01:50:24Z; the new web's first hour, from S3 2026-12-23T01:50:29Z .. 2026-12-23T02:50:29Z
read whole: 2 file(s), cpt-studio-access.log, cpt-studio-access.log.1; the earliest line read 2026-12-22T00:04:22; lines without a time in the cpt_studio form (not counted): 0
== the hour before: 2026-12-23T00:50:24Z .. 2026-12-23T01:50:24Z
  cpt: 35 requests; 2xx 9, 3xx 5, 4xx 21, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 20, p50 3 ms, p95 4 ms
    GET /login/: 6, p50 5 ms, p95 10 ms
    GET /static/*: 4, p50 3 ms, p95 4 ms
    GET /: 3, p50 7 ms, p95 7 ms
    HEAD /: 2, p50 6 ms, p95 9 ms
  admin: 27 requests; 2xx 3, 3xx 16, 4xx 8, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /: 13, p50 4 ms, p95 10 ms
    GET other: 8, p50 5 ms, p95 6 ms
    HEAD /: 3, p50 3 ms, p95 4 ms
    GET /login/: 2, p50 8 ms, p95 16 ms
    GET /static/*: 1, p50 3 ms, p95 3 ms
  other: no request
== the hour after: 2026-12-23T01:50:29Z .. 2026-12-23T02:50:29Z
  cpt: 1343 requests; 2xx 1298, 3xx 4, 4xx 41, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET /health/: 1248, p50 3 ms, p95 4 ms
    GET /login/: 30, p50 4 ms, p95 7 ms
    GET other: 22, p50 4 ms, p95 7 ms
    HEAD /static/*: 11, p50 2 ms, p95 2 ms
    GET /static/*: 9, p50 3 ms, p95 5 ms
    GET /: 3, p50 4 ms, p95 19 ms
    GET /api/bulk: 3, p50 52 ms, p95 84 ms
    GET /api/session: 3, p50 17 ms, p95 22 ms
    GET /api/dictations: 2, p50 3 ms, p95 11 ms
    GET /dictation: 2, p50 4 ms, p95 9 ms
    GET /dictation/: 2, p50 3 ms, p95 36 ms
    GET /ops/: 2, p50 3 ms, p95 6 ms
    GET /api/billing: 1, p50 7 ms, p95 7 ms
    GET /api/billing/activity.csv: 1, p50 7 ms, p95 7 ms
    GET /api/encounters: 1, p50 3 ms, p95 3 ms
    GET /ops/billing: 1, p50 7 ms, p95 7 ms
    POST /login/: 1, p50 146 ms, p95 146 ms
    POST /logout/: 1, p50 18 ms, p95 18 ms
  admin: 132 requests; 2xx 24, 3xx 27, 4xx 81, 5xx 0; 429 0, 503 0; the document view: 0 answers, 200 0, 304 0, other 0; 304 on a document view 0
    GET other: 76, p50 3 ms, p95 5 ms
    GET /: 18, p50 4 ms, p95 24 ms
    GET /health/: 9, p50 3 ms, p95 4 ms
    HEAD /: 8, p50 2 ms, p95 7 ms
    GET /login/: 7, p50 5 ms, p95 6 ms
    GET /static/*: 6, p50 2 ms, p95 3 ms
    HEAD /static/*: 4, p50 2 ms, p95 2 ms
    GET /api/session: 3, p50 3 ms, p95 5 ms
    GET /ops/people: 1, p50 3 ms, p95 3 ms
  other: no request
== 5xx, every host, every request but /health/ (9.8 as the lead's ruling R3P-1, D-R2-55: a count, never a rate)
  the new web's first hour, from S3: 0
  the hour before S1 (context only, never judged): 0
  every request to /health/ set aside, never counted here: the hour after 1257 (5xx 0), the hour before 0 (5xx 0); the availability record to 2026-12-23T02:00:47Z
no 5xx from the new web in its first hour, from S3, to any request but /health/ (the hour before 0, context only); /health/ 5xx after the availability record's end: 0: none to judge

## The cost

- **At install: nothing.** One free token count; no document, nothing generated.
- **After it:** a coding costs what it did: no request, prompt or model moves. A date the guard refuses still costs a third read.
- **No paid check was made for this release:** what moves is how a PDF is read here, before anything is sent.

## Deviations and findings

- **None from the declaration in force.** The drain ran to the installer's own bound of 600 s: no connection was left to the old web,
  and two old nginx workers were still shutting down (`bounded_out` true). The new pair served from 01:50:29Z throughout.
- **Two findings made after the revision had merged, both of the texts the bulk upload's date check reads.** They were found by reading
  the fonts whose words this release splits and release 5.1 does not, and are named in the declaration and in the owner's message:
  (a) in a font of two-byte codes that gives no width for its space, the space a page draws was shortened with the one that parts two
  pieces, so in bold that Chrome makes itself "DOS: 12/14/2026" can read "DOS: 1 2/14/2026"; (b) in the laid-out text two text objects of a
  line are put in columns by the page's mean width of a sign, so a row's number and the date beside it can still meet. They did not hold
  the release back: the fonts are uncommon, two separate AI reads must give a bulk date alike, release 5.1 reads the same pages no
  better (44 wrong dates accepted on 1,162 printed pages, 43 now), and two published faults would have stayed on live meanwhile. Where such
  a text makes the check refuse a right date, a third AI read is asked, and settles it when it is sure. The change that was to cure them
  (release 5.3, pull request #1606) is withdrawn by the owner's decision of 2026-12-23: the agents take care of the date of service, and no more rules are written for it
  (docs/foundation/rulings/2026-12-23-cpt-studio-date-of-service-by-agents.md).
- **A disk at 92% when the window opened,** which the health check of this host blocks. The lead's own finished test copies, 7.0 GB of
  made-up documents, went through the approved shredder first, their logs kept; 90% at 01:48:14Z, before the image. The comparison and the
  first preflight, which only read, ran meanwhile.
- **One stop of the lead's own tools before the declaration:** at 01:05:40Z the final check stopped on a citation value not yet written. It
  was written and the check run again whole.
- **What the database had put in the swap file before its limit is still there:** 4,079,616 bytes. It goes when it is used or the container is
  replaced. The declaration names it.
- **A correction:** the declaration of the database's own act (#1604) says that release 5.1's installer refuses the one byte. Only its
  `verify` does; its other phases start their containers as before.

## Known limits

The declaration's Known limits and What is not claimed stand as written. The ones to remember first:

- a page whose own content names a filter by its short name (`/Fl`), whose font map has some 39,000 to 65,000 entries or more, or whose
  embedded Type 1 font program has a glyph name that is no UTF-8, is said to be unread, and the bulk upload's date check has no text of
  it: none of 1,814 ordinary PDFs has one;
- in a few uncommon fonts a page printed from Chrome can still be read, for the bulk upload's date check, with a row's number run into the
  date beside it or with a date cut in two (the two findings above);
- a part of a page that cannot be read and may cover less than a quarter of it, with others like it, is left out without a word, as before;
- every PDF compared was made up or from the libraries' public test sets: no real doctor's document was;
- the older QuillMD application keeps pypdf 6.21.4 by a named exception, until it takes 7.2.0 or later in a change of its own.

## The switch-back pair

Release 5.1's, `e39a44bbe97e`, image `sha256:2d926a577f33`, kept and read by the post-check. The way back is
`act_r52.sh switch-back`: `switchback_read_r52.sh` first, then a decision file, then the pair on 9150 (RUNBOOK-r52.md, item 12),
with the same nine models. The two advisories apply again under it, and its containers have the limit in the form a daemon-reload lifts; it lets
a document whose coding reads have begun finish, and stops the ones queued or still in the specialty check, each to go on only by a
person's Resume. Rehearsed on the test copy, not run on live.

## What is left

- The older QuillMD application takes pypdf 7.2.0 or later in a change of its own; its exception for CVE-2026-150312 goes then.
- Pillow's advisory CVE-2026-137940 stays set aside by its id until 13.1.0 can be pinned.
- The bulk upload's date reads and the document search stay on Claude Fable 5.2 until a paid test shows them on Opus 5.6.
- Handwriting, crowded tables, very small print and photographs of pages: not tried with the second reading's places (release 5.1).
- After the host's next daemon-reload: memory.swap.max of all four containers, read once more.

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Under `/home/claude/cpt-studio-install-20261023/`:

- `app-20261223T015009367609Z-01-migrate.log` `3b2acf488803be14`
- `app-20261223T015009367609Z-02-nginx-t.log` `a2c649e896c545f1`
- `app-20261223T020053190625Z.json` `d394c2c5b2a76496`
- `converter-20261223T014930724671Z.json` `5b2fe5227712e042`
- `image-20261223T014821339514Z-01-docker-build.log` `1f58691890112a2b`
- `image-20261223T014905705763Z.json` `e1d651317259fd3a`
- `preflight-20261223T014205633538Z-01-nginx-t.log` `cb3f1e3351b72d71`
- `preflight-20261223T014212834881Z.json` `a7690dfab2c4a30a`
- `preflight-20261223T014945256229Z-01-nginx-t.log` `0a2adcf0e9094154`
- `preflight-20261223T014951116152Z.json` `0b63e152a3fca7b3`
- `verify-20261223T020112761834Z.json` `345e64ff7c0fadf3`

Under `/home/claude/cpt-r52-act-20261222/release/act/`:

- `act-r52-preflight.log` `5d100dbaa4c277db`
- `act-r52-image.log` `2fc68f911c762424`
- `act-r52-converter.log` `01ea67acfc3eda10`
- `model-access-20261223T014936Z.txt` `56e837c720ab72d8`
- `act-r52-preflight-before-app.log` `f2c771bd7e3a1715`
- `pre-app-r52-092e31de84f3.log` `78de3051f62a56a7`
- `act-r52-app.log` `3252b84d72472941`
- `act-r52-verify.log` `efb52b0f2954c5f2`
- `post-check-r52-20261223T020125Z.log` `1d446cd87f37e437`
- `baseline-r52-before-preflight-20261223T014157Z.txt` `cb8b9fa317216e05`
- `baseline-r52-pre-app-20261223T014956Z.txt` `7cb3ef653fcba839`
- `baseline-r52-after-20261223T020126Z.txt` `5a0f22f5ecdf2fdd`
- `ci-revision-final-20261223T013306Z.txt` `4b789f268dfa0702`
- `main-diff-r52-20261223T013301Z.console` `01820ee6ceb3bdd9`
- `live-check-20261223T020139Z/summary.json` `739d5993ea7238da`

Under `/home/claude/cpt-r52-act-20261222/lead/`:

- `told/told-1.md` `212d8553acdc02e6`
- `told/told-2.md` `9e345dcd0a75e371`
- `swap/act-20261222T200555Z.log` `bcfd073c61be5971`
- `swap/reload-20261222T204225Z.txt` `23d1010bd6f5cafb`
- `ci/main-reading-20261223T012632Z.txt` `7544c48f1d63b82e`
- `ci/pr-reading-20261223T004900Z.txt` `91569f0690458d46`
- `proof/092e31de84f3/result.json` `71c6a7c9ca6b6061`

## The told messages

- **2026-12-22, 22:44:32Z** (a status message): the install moves to about 5 to 6:30 pm Pacific; the row-number problem was found and is
  fixed first; in very tight layouts both versions can still run two numbers together.
- **00:49:48Z** (`told/told-1.md`): stay off, and run no other installer on the server, from 01:05 UTC until told; the window 01:10 to 02:30
  UTC; what it installs; nothing changes in daily use; what was tested; the uncommon fonts and what a wrong date there would need; no AI
  cost, billing off, one free check of the live key; what a switch-back would do; nothing needed from the owner.
- **02:02:38Z** (`told/told-2.md`): installed, open again, other installers may run; the two fixes and the memory fix; the one known problem and
  that its fix comes with the next update; the first hour's error log is read after 02:50 UTC; the clean-up waiting for the owner's word.

The owner sent no message between the first and the last. That the fix comes with the next update no longer holds: told on
2026-12-23, about 15:21Z, with the reason.
