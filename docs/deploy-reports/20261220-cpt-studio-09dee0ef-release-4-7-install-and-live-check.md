# CPT Studio release 4.7 (c5ff09f6387e to 09dee0ef3f3b): the quote check on pages with no text layer, the section words, the document quotes shown as written and the ICD-10-CM Index given to the checker, installed live on 2026-12-20 - the post-check exact, the live check 75 of 75 and the first hour

**Outcome.** Release 4.7 was installed on 2026-12-20 in its told window (14:45-16:45 UTC). It ran under one declaration
and went through the ruled-act door, each phase's receipt read before the next. It brings, to every practice:

- **the quote check (R47-1 to R47-7).** It covers a coded line whose quotes come only from a scan, a photo or drawn text.
  A second reading of the page images checks each quote, and each quote shows what that reading found ("Second reading of
  the page image: ..."). The line stays ready only if every quote was read on its page; otherwise it waits for review.
  No code is changed. The installer writes the switch on (`CPT_STUDIO_QUOTE_CHECK=on`).
- **the document quotes (D1148, D1154, D1160).** A quote CPT Studio verified as the document's own words is shown exactly
  as the document has it. Everything CPT Studio writes is still filtered, so no customer learns which AI vendor is used.
- **the section words (D1153).**
- **the ICD-10-CM Index lines given to the checker** (slices 1 and 2, D1149, D1158). The descent waits for its redesign.

The release is PR #1587, merged as `09dee0ef`. The blue/green switch ran from 9151 to 9150 at 15:15:45Z. 301 availability
samples were taken during it, and every one answered 200. No migration ran, as declared. Billing stayed off, Dictation
stayed on with both modes live, and the clinical counts did not move. The post-check ended exit 0 with 0 unexpected
differences. The live check ran as packaged and passed 75 of 75. It opened no document and sent nothing new. The install
made no AI call.

**Nothing in the act departed from the declaration.** Around it, the following are set out under Deviations:

- main's cpt-studio citation took about 126 minutes instead of about 100;
- the paid-test record was filled in a lead copy, not in the package;
- the lead's fill script failed three of its own assertions before it ran;
- the other lanes started after the install-finished line and before the access report at S3 + 1 h.

## The revision, the declaration and the citations

- **The revision** is `09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5`. It is the merge of PR #1587
  (`feat/cpt-r47-release-20261220`, final head `8e937a1b7834`) on `main` at 2026-12-20T12:07:50Z, made by
  `scripts/merge-pr.sh` (D1179).
  - Its parents are `fb891bc9` (PR #1586's merge, release 4.6's act report) and `8e937a1b`.
  - Its tree `2d2bd5d6` is the final head's.
  - From release 4.6's revision `c5ff09f6` it changes 76 files (+86,251 -3,378): 71 under cpt-studio/, 4 under docs/,
    and the CI script. That is three first-parent merges, #1585 to #1587 (the declaration's DELTA_SHIPPED).
- **Its citation on `main`** was read at 14:20:09Z by full sha and by branch. Both views showed the same three runs, each
  `success`, and nothing in flight on main:
  - CI `50623037914` (12:07:52Z-12:33:02Z);
  - secrets-scan `50623037893`;
  - cpt-studio `50623037916` (to 14:13:44Z).
- **The full suite** ran at the release head `5d36d717`, whose cpt-studio/ is the revision's byte for byte. It ran from
  05:35:18Z to 10:29:03Z:
  - Django: 266 of 266 modules exit 0;
  - test_web_process: 36 OK;
  - ops: 1,505 OK;
  - verification: 57 OK;
  - node: app 323, billing 105, dictation 258 and bulk 428; test_walk 179 of 179 with Playwright and 123 of 137 as CI
    runs it;
  - the browser gate: 12 of 12;
  - the CI script's own checks: 19 PASS and 1 FAIL. The failure was a release-3 pin list still naming a test 4.7 had
    renamed. The list was repaired in `ee0bf788`, and the three CI checks re-ran green at `8e937a1b` (SUITE_RESULT,
    BROWSER_GATE; D1176).
- **The package's own tests at the revision:** 19 of 19 exit 0, 1,593 of 1,593 checks, summary `4c99efb1d12d79df`. The
  mutation batch on the revision killed 133 of 133 mutants, controls 22 of 22, each restored sha256-equal
  (PACKAGE_TESTS_RESULT; D1179, D1181).
- **The rehearsal of record** passed at the revision, 13:09:42Z-13:14:57Z (D1182):
  - REHEARSAL PASS, with 70 GATE PASS in the harness log, 1 in rehearsal.log and 0 GATE FAIL;
  - its steps: live0 13, forward 22, bulk 8, back 15, again 12;
  - every load sample 200;
  - ACT_MINUTES 2 (67 s), the pip layer cached.
- **The paid tests at the release head** cost $12.994272 in all (PAID_CHECKS_RESULT):
  - the quote check: 6 of 6 EXACT ($5.050712, D1164);
  - the Index given to the checker: 6 of 6 by the lead's hand reading ($4.495240, D1169);
  - the eyes documents e1-e4: 3 of 4. The failure, e2, is the pre-existing section-reader hold after END: safe, not
    repaired in 4.7, and its own item (D1167, D1179).
- **The held check** (14:18:08Z) read `possibly held: 4`: the 2026-11-29 QuillMD front page and the database swap-limit
  restores of 2026-11-30, 12-02 and 12-05. Each was judged NOT HELD for releases 4.3's to 4.6's reasons (D1183).
- **Before the act, the owner was told** in one message, the last of its turn, at 13:16:49Z (transcript line 6723). It
  said:
  - what installs and when;
  - the stay-off from 14:00Z and the one reload;
  - the money and the switch-back's limits;
  - that nothing was needed from him.

  It is kept at `pending/told-r47/told-1.md`. He sent no reply before the commit. Item 8's reader was positive-controlled
  on his four earlier messages of the session (OWNER_REPLY "none").
- **Item 8's reading** (`baseline_r47.sh`, read_at 14:25:35Z, exit 0, stderr empty, the swap limit held) became the
  declaration's Baseline block. Also from item 8:
  - MAIN_DIFF reading 1 at 14:25:38Z read `diff rc` 0, EQUAL, with origin/main the revision;
  - the dry pre-app (TAG `item8-dry-142535`, on the rehearsal's image) read PRE-APP PASS;
  - DECLARATION PRECHECK PASS and DECLARATION ACT CHECKS PASS.
- **The declaration** is `docs/foundation/mutations/20261220-cpt-studio-release-4-7-install.md` (856 lines, sha256
  `685e7c33009e4452`).
  - It was committed as `84d12773` at 14:26:23Z on `docs/cpt-r47-declaration-20261220` and pushed with a declared
    typecheck skip.
  - PR #1588's runs ended green.
  - MAIN_DIFF reading 2 at 14:50:00Z read EQUAL. `scripts/merge-pr.sh 1588 --merge` then merged it at 14:50:18Z as
    `26a016b00595797b505a6dee67e13dbb25517def`. Its parents are the revision and `84d12773`, and its diff from the
    revision is the declaration alone (+856).
  - The merge commit's runs were read by full sha and by branch, the same in both, before the window's act began:
    CI `50639811866` (success, 15:12:36Z) and secrets-scan `50639811817` (success).
  - MAIN_DIFF reading 3 at 14:50:32Z, against the merge commit, read EQUAL.
- **The act checkout** is `/opt/meddoc-pro/.worktrees/cpt-r47-act-20261220`, detached at `26a016b0`. Its declaration is
  byte for byte the committed one. It holds two 0600 files made by the runbook's own readers:
  - `DECLARED_BASELINE.txt`, byte for byte item 8's reading (sha256 `93a05f5970212d9f`);
  - `EXPECTED.txt`, empty: release 4.7 declares no database delta, and the reader found its heading once.

## The window (2026-12-20, 14:45-16:45Z)

- **14:51:01Z, the preflight health check, report-only:** 🟡 for disk at 84% (93G free), every other check green, no
  auto-fix (`docs/preflight-reports/preflight-20261220T145101Z.md`, untracked by design).
- **14:51:18Z, QUIET-HOLD set.** No other lane's workflow, test copy or paid test was running. Both suite slots were
  free, and no probe or rehearsal container was up.
- **14:51-14:54Z, the inert pass** (`lead/inert_r47.sh --apply`): 55 package script names, 122,968 copies, 122,575 made
  mode 000, and **0 readable copies left**. The package's own scripts were readable at their list sums.
- **15:13:19Z, BASELINE PASS** (`baseline_diff_r47.sh`): 407 rows exact; 40 coding rows as members' finished coding moves
  them. `dictation.sweep` grew 36,972 -> 37,067 (a count that may only grow), and `r43_bulk_rate` stayed 0 -> 0.

Every phase ran through `act_r47.sh` and the door, each ending exit 0:

| phase | from - to (UTC) | receipt | what it read or did |
|---|---|---|---|
| preflight | 15:13:25-15:13:37 | `preflight-20261220T151333007958Z.json` | the host, the co-tenants and release 4.6's pair read |
| image | 15:13:50-15:14:23 | `image-20261220T151418369705Z.json` | `cpt-studio:09dee0ef3f3b` = `sha256:fb8d3a07e267`; the pip layer cached; build 26 s; the converter self-test passed |
| converter | 15:14:34-15:14:46 | `converter-20261220T151443949671Z.json` | release 4.6's converter replaced; `fb8d3a07e267` running with no network |
| preflight (TAG before-app) | 15:14:51-15:15:04 | `preflight-20261220T151458717752Z.json` | read again within 900 s of the pre-app reading |
| pre-app (`pre_app_r47.sh`) | 15:15:10-15:15:15 | `act/pre-app-r47-09dee0ef3f3b.log` | PRE-APP PASS: pending none; the serving pair release 4.6's on 9151 with the declared figures; the reading equal to the Baseline |
| app | 15:15:22-15:18:20 | `app-20261220T151815633981Z.json` | blue/green 9151 -> 9150; 301 of 301 samples 200; the drain of 9151 130.3 s, 0 connections; billing off; coding live, effort high; 8 documents at once, 25 US dollars; Dictation live in both modes; the seven feature settings, `CPT_STUDIO_QUOTE_CHECK=on` among them; the stored states recomputed: 151 encounters, 0 changed |
| verify | 15:18:45-15:18:58 | `verify-20261220T151854027678Z.json` | "installed 09dee0ef3f3b verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy: 2 finding(s) (D27)" |

The app's steps were:

- S1 15:15:39.675Z;
- S2 15:15:43.222Z;
- S3 15:15:45.017Z, with the switch applied at 15:15:45.963Z (the stage after, `5939fd71...`, is STAGE_9150);
- S4 15:15:48.890Z;
- S5 15:15:58.538Z;
- S6 15:18:09.768Z.

The app's one item for the owner is the standing one release 4.6's app printed too: "the tables of the Fable coding
build already hold rows". It is no finding. The verify's two TLS policy findings are the standing D27 item: TLSv1.3
ChaCha20 negotiated on cpt.quillmd.com and admin.quillmd.com, the same as release 4.6's verify.

## Each declared row against what was read

**The post-check** ran at 15:26:12-15:26:19Z, no sooner than ten minutes after S1 and S4 (`ACT_STARTED`
2026-12-20T15:13:52Z, the image log's start). It ended **`post-check exit 0`** (`act/post-check-r47-20261220T152612Z.log`,
sha256 `dde362eada4519cb`):

- **the database:** 0 unexpected differences against the reading app ran on (`baseline-r47-pre-app-20261220T151510Z.txt`).
  EXPECTED holds no row, and none was needed: release 4.7 declares no database delta. 0032 is still the last migration
  applied, and the database container is as declared (`1c5498b3aacc`, started 2026-12-18, no restart);
- **health:** status ok and database ok, serving the revision (digest `1f1a23a0c455ad4f`);
- **the co-tenants:** green;
- **the ingress:** quillmd-cpt is the revision's stage for 9150 (`5939fd71656a`), and the certificates are as before;
- **images:** release 4.6's `507327216412` is kept with its revision `c5ff09f6387e` (the switch-back's way back);
- **the web and the worker:**
  - the web started at S1 and the worker at S4, with no restart and no kill for memory;
  - the web runs one gunicorn master and four workers;
  - both hold the declared seven feature settings, the coding figures 8 and 25, and the worker's cap
    (`memory=2684354560 memory_swap=2684354560`);
  - Dictation's settings and modes are as release 4.6's;
- **billing:** off, with no payment key and no billing row;
- **use:** no document made since the reading app ran on, and the record equation holds since S4;
- **the phases:** in order.

## The live check: run as packaged, 75 of 75

The live check (`live_check_r47.py --mode live`, 15:26:31-15:26:33Z, the newest passing post-check log given) ended
**75 of 75 checks passed** (`lead/live-check-20261220T152631Z.console`, sha256 `cef39b002a877a2d`;
`act/live-check-20261220T152631Z/`). It opened no document and sent no AI request. Release 4.7's rows:

- the revision's client header (`customer-2026-12-18`) answered 200, and release 4.6's (`customer-2026-12-16`) 409
  `client_outdated`, so a page of release 4.6 left open is told to reload;
- the page shell names this tree's `app.0179d4098342.js`, `styles.f1352056d7d6.css` and `bulk.c1a2cd1d86f9.js`. Each
  hashed file answered 200 and immutable, and `dictation.js` and `dictation.css` are hashed as this tree hashes them;
- the served app.js carries the quote check's words: READ_PREFIX ("Second reading of the page image: ") and READ_WORDS'
  five answers;
- release 4.6's rows are carried: the plain page words, the upload name rule, the accept list and the "Upload many" link;
- also passing: billing's 404s with billing off, the member's 404 on /ops/, the GI agent's sign-in and sign-out (the
  ended session replayed 401), and the admin rows (the AMA line and the hashed fonts).

**No live walk was planned or run** (RUNBOOK item 11.9). The quote check reads only pages with no text layer, and the
document quotes only a coded round's own quotes. Their paid end-to-end runs are release 4.7's three paid tests on their
test copies, never a real doctor's visit.

**The install finished:** QUIET-HOLD was removed at 15:27:07Z. The owner was told in one line, the last message of its
turn, at 15:27:38Z (transcript line 7934; kept at `pending/told-r47/told-finished.md`): CPT Studio is his and the
members' to use, the stay-off is over, an open page reloads once, and the first hour's reading is still to come.

## The access report (S3 + 1 h)

`REV=09dee0ef... DECL=docs/foundation/mutations/20261220-cpt-studio-release-4-7-install.md access_report_r47.sh act`
ran at 16:16:07-16:16:09Z, exit 0 (`lead/access-report-act-20261220T161607Z.console`, sha256 `34784028eea495a3`). It read
both access log files whole (`cpt-studio-access.log` and `.1`), with no line lacking a time. The windows come from app's
own receipt:

- **the hour before S1** (14:15:39Z-15:15:39Z): cpt 2 requests, admin 16, 5xx 0 (context only, never judged);
- **the new web's first hour from S3** (15:15:45Z-16:15:45Z): cpt 355 requests (2xx 328, 3xx 3, 4xx 24, 5xx 0) and
  admin 44 (2xx 18, 3xx 21, 4xx 5, 5xx 0). The 4xx are the live check's own refusals (billing off, /ops/ as a member,
  the outdated client's 409, Dictation answering as an unknown path) and sign-in pages. The /health/ requests (310 in
  the hour, 5xx 0) are set aside, as the availability record judges them.

**The verdict: no 5xx from the new web in its first hour to any request but /health/, and no /health/ 5xx after the
availability record's end.** Nothing to judge, so no STOP AND JUDGE. The hour after also shows the members' own use after
the install-finished line (`GET /api/encounters` 7, two sign-ins), each answered.

## Measured times

- The act's changing phases ran from the image's start, 15:13:50Z, to app's end, 15:18:20Z: about 4.5 minutes. App alone
  took 2 min 58 s, the drain of 9151 being 130.3 s of it. The rehearsal's ACT_MINUTES 2 (67 s) does not count the drain
  or live's reads.
- From the declaration's merge (14:50:18Z) to the install-finished line (15:27:38Z): 37 minutes. Of these, 22.5 were the
  wait for the merge commit's CI.

## The cost

- At install: nothing. No AI call by the act, and the live check sends none.
- The paid tests for release 4.7 at its release head: $12.994272 (PAID_CHECKS_RESULT).
- After install, on the funded account with billing off, the costs are the declaration's:
  - the quote check: one more send on a round with an uncited line quoted from a picture or drawn-text page;
  - the Index: about $0.02-0.06 per round's checker request.

## Deviations and findings

- **main's cpt-studio citation on the revision took about 126 minutes** (12:07:52Z-14:13:44Z) against the 100 expected.
  Items 6 to 9 therefore began at 14:14Z rather than at 14:00Z. The act still began well inside the window (15:13Z). No
  gate was shortened.
- **The paid-test record:** the package's PAID-CHECKS.md was left as packaged. Its own test (`t_docs_r47.py`) requires
  its four placeholders until the ledgers exist, so filling it would have voided the package's proven state. The lead's
  filled copy (`lead/PAID-CHECKS-filled.md`, sha256 `bb3b919b2b8e6d31`) carries the results. Each figure in it was
  asserted against D1164, D1167, D1169 and D1179, and PAID_CHECKS_RESULT is its paragraph word for word (D1183).
- **The lead's fill script refused three times before it ran.** None of the refusals read or changed anything live:
  - a transcript prefilter that could not match escaped text;
  - the before-told reading's exit file holding `exit 0` rather than `0`;
  - the reading's `read_at` one second later than its file name.

  Each was corrected by a counted edit. The fill then passed every assertion.
- **The told message and the compaction summary:** a context summary written at about 14:11Z said the told message had
  not been sent. The transcript shows it was sent at 13:16:49Z, ending its turn. The transcript is the record, and
  OWNER_TOLD names it.
- **The other lanes started before the access report.** QUIET-HOLD was lifted at 15:27:07Z, as the runbook orders, and
  three lanes started at about 15:30Z (wf_a5de1f57-933). None touches live, and the access report reads live's nginx log
  alone:
  - an offline builder of anesthesia's next paid-test copy (no paid, docker or provider step);
  - two detached full suites on the test Postgres, under suite slots 1 and 2.
- **Findings:** none.

## Known limits (from the declaration; unchanged)

The declaration's Known limits stand as written. In short:

- the quote check, the section words, the document quotes and the Index have no switch the practice sees;
- R47L-CLIN-A and R47L-CLIN-B (the quote check's held-line wording);
- the quote check's worst case at 8 documents at once passes CODE_STALE_SECONDS_QUOTE_CHECK, with no practical effect;
- the narrowed identity claim (R47ID-2);
- the document quotes' limits DQR-1 and DQR-4. DQR-2, DQR-3 and the bulk date card's unfiltered model words are the
  model-written-words item's;
- the section words' CLIN-1;
- the Index's 978 unresolved and 25 ambiguous references, about 96 MB a release in the worker, and no descent;
- the switch-back's limits, read in release 4.6's code;
- the paid figures are made-up documents only;
- release 4.6's own limits.

**The section-reader hold after END** (the eyes copy's e2, D1167) is NOT CLOSED. It is safe: a correct diagnosis goes to
a person. It is its own item after this release, with Fable brief 3 waiting for the owner's answer.

## The switch-back pair

Release 4.6's pair is `c5ff09f6387e` with image `sha256:507327216412...`, kept and verified by the post-check. The way
back is `act_r47.sh switch-back`:

- `switchback_read_r47.sh` first;
- then a SWITCH_BACK_DECISION_FILE;
- release 4.6's pair with `--provider-mode disabled --coding-mode live --authorization-ref
  docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`;
- the switch from STAGE_9150 back to STAGE_9151;
- nothing of the database undone (no migration).

Its limits are as told: Dictation Studio shows but sends nothing; the quote check's runs drop out of release 4.6's
Spending figures (R47SW-1); a held line stays "Needs your review" without its second reading; an Index-given round goes
on only when a person resumes it; verified quotes are filtered again; an open page reloads once. Not run.

## The owner items still open

- **The eyes owner's first sign-in** (release 4.6's, not this act's): `owner-eyes`'s change flag still read 't' at
  14:25:35Z. Its 72 hours from release 4.6's provisioning (2026-12-19 20:39:59Z) run to 2026-12-22 20:39:59Z. After that,
  an operator's reset on the console gives a new password and a new 72 hours.
- **Two Fable briefs for the owner to paste (D804):**
  - the ICD-10 Index descent's redesign, brief 2 (`/home/claude/cpt-icd10-redesign-20261220/fable-brief-2-index-walk-20261220.md`);
  - the section reader's hold after END, brief 3 (`/home/claude/cpt-icd10-redesign-20261220/fable-brief-3-section-reader-20261220.md`).

## Close-out

Done at 16:17-16:19Z (`lead/closeout-20261220T161721Z.console`):

- **release 4.7's act checkout is KEPT** for a switch-back: `/opt/meddoc-pro/.worktrees/cpt-r47-act-20261220`, at
  `26a016b0`, with its 0600 DECLARED_BASELINE.txt and EXPECTED.txt.
- **release 4.6's act checkout** `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219` was removed. Its two untracked
  evidence copies were removed with it after their sha256 (`5255fe965c9e31d0`, `93e03b9edb774071`) matched release 4.6's
  report; the reading's original is kept at release 4.6's `lead/fill/item8/`.
- **seven clean, detached lens worktrees** were removed: lens-mw-leak, lens-mw-overfilter, lens-mw-decide, lens-an-clin,
  lens-an-ident, lens-an-act, lens-an-pass.
- **four clean worktrees of merged branches** were removed, and their branches retired with `scripts/retire-branch.sh`,
  remote and local, with no remote head left: `feat/cpt-r46-quote-check-20261218`,
  `feat/cpt-r47-quote-check-20261218`, `feat/cpt-r47-doc-quotes-20261219` and `docs/cpt-r47-declaration-20261220`.
  The last one's remote deletion needed the pre-push hook's declared typecheck skip (a reason file); the first run was
  refused and changed nothing.
- **the package's scratch** (`release/scratch`, about 16 GB of test and mutant worlds, the inert copies among them) is
  being reaped through the sanctioned path (`lead/reap_r47_scratch.sh`, release 4.6's script re-aimed, detached, idle IO
  priority). Steps 1-2 are done:
  - every cited run's top-level files, 239 of them, were kept sha256-held in
    `/home/claude/cpt-r47-act-20261220/kept-scratch-20261220/`. The declaration's `scratch/test-work-20261220T120926Z/summary.txt`
    and `scratch/mutants-20261220T122237Z/summary.txt` are now there, at the same sha256;
  - the folder was moved into the session scratchpad.

Still to do, each by the sanctioned path:

- the scratch reap's end (files shredded, refused, failed);
- release 4.6's dry checkout `/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219-dry`. It hosts the reaper that release
  4.6's own scratch reap is still running, so it is retired when that ends;
- release 4.7's release worktree `/opt/meddoc-pro/.worktrees/cpt-r47-release-20261220` and its merged branch. Two
  detached full suites now running use harness copies derived from its suite folder, so they are retired after those
  suites end;
- the remaining inert package-script copies under `build/` and `rehearsal-1/`, and the rehearsal's root-owned synthetic
  keys (the documented root-via-docker path);
- the session's scratch at the session's end.

The rehearsal images `cpt-r47-test:*` are kept (RUNBOOK item 3).

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Receipts under `/home/claude/cpt-studio-install-20261023/`:

- `preflight-20261220T151333007958Z.json` `5d74cbe726c6dda1`
- `image-20261220T151418369705Z.json` `dec58fbf4f84ff70`
- `converter-20261220T151443949671Z.json` `3f4bad4bfdbc0ad2`
- `app-20261220T151815633981Z.json` `8a4cecd0d2bb3310`
- `verify-20261220T151854027678Z.json` `b0b5b006b0e2f1c2`

The act's logs under `/home/claude/cpt-r47-act-20261220/release/act/`:

- `act-r47-preflight.log` `80043d4b5113bd8d`
- `act-r47-image.log` `d45357b0b304e6f6`
- `act-r47-converter.log` `7f8399fb91c214d4`
- `act-r47-preflight-before-app.log` `eacee7b965765375`
- `pre-app-r47-09dee0ef3f3b.log` `a6cde6f883db2e63`
- `act-r47-app.log` `610d085d95059abd`
- `act-r47-verify.log` `d9e66f1e0bf6cce4`
- `post-check-r47-20261220T152612Z.log` `dde362eada4519cb`
- `baseline-r47-pre-app-20261220T151510Z.txt` `b45fd081dfbe3c84`
- `baseline-r47-after-20261220T152613Z.txt` `4eebc7cc941ac41b`
- `held-check-20261220T141808Z.txt` `f16bcf3d3474c707`
- `main-diff-r47-20261220T142538Z.console` `377690d92d3490ea` (reading 1)
- `main-diff-r47-20261220T145000Z.console` `ca4461a5d25e7afc` (reading 2)
- `main-diff-r47-20261220T145032Z.console` `dcd11cd0be5efdc1` (reading 3)

The lead's consoles under `/home/claude/cpt-r47-act-20261220/lead/`:

- `phase-preflight-1.console` `0cb8831123dd08dc`
- `phase-image.console` `c8ad8a9d7bf9ae80`
- `phase-converter.console` `f724d10573c76d09`
- `phase-preflight-before-app.console` `a671d2f393b84dfd`
- `pre-app-window.console` `a6cde6f883db2e63`
- `phase-app.console` `e9817965023b5495`
- `phase-verify.console` `5ed4f64f206daa35`
- `post-check-window.console` `dde362eada4519cb`
- `live-check-20261220T152631Z.console` `cef39b002a877a2d`
- `baseline-diff-20261220T151316Z.console` `4e7471aa28e65ed0`
- `inert-apply-20261220T145122Z.console` `5ad473b6bbe98fe4`
- `fill/item8-run-20261220T142535Z.console` `863bb40a6972c3cb`
- `access-report-act-20261220T161607Z.console` `34784028eea495a3`
- `fill/item8/baseline-r47-item8-20261220T142535Z.txt` `93a05f5970212d9f` (the Baseline)
- `ci/ci-citation-09dee0ef.txt` `784deb9a4cc3588f`
- `ci/ci-citation-26a016b0.txt` `6faa3da8fa3ce608`
- `PAID-CHECKS-filled.md` `bb3b919b2b8e6d31`

The told messages, under `/home/claude/cpt-lead-20261220/pending/told-r47/`:

- `told-1.md` `a30404a00962cd10`
- `told-finished.md` `63246d50683c46be`

The lead's record is DECISIONS.md D1162-D1185 (/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md).
