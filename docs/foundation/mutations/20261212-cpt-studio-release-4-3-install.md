# Prospective declaration: CPT Studio release 4.3 (44653d9de10b to acd18b7a8eba), the bulk upload - "Upload many": up to 20 PDF files a batch, each file's date of service read by Fable agents before it is coded, one batch at a time a person - blue/green over release 4.2 with the site kept online: no migration, no secret, no nginx change, billing off, Dictation as release 4.2 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261212-cpt-studio-release-4-3-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says
who fills it and from what read); act_r43.sh refuses the committed declaration while one is left. The binding lines
below - the revision, the pair this act replaces, the act checkout in parentheses, the package as run, the feature,
billing and payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 4.3
runs no access act), the stages, the Baseline block, the database container's line below it and the deltas table
(EMPTY: release 4.3 declares no database delta) - are read by act_r43.sh, pre_app_r43.sh, baseline_diff_r43.sh,
post_check_r43.sh and live_check_r43.py in exactly these forms. The draft's own consistency is held by
tests/t_docs_r43.py. Provisional: the revision is PR #1569's merge commit, unknown until repair 20 lands and #1569 merges
(REPOINT-r43.md). -->

Authority: the owner's D775 ("then start these 2 task both are high prioroty" - the bulk upload resumed to release, its
own release 4.3: the lead's D775 plan), D566 (the dates fully automated with agents: "if a person uplaod like 100 files
how could he or she apply all the dates i want all being autoamted with agents"), D567 (the date agents are Fable),
D568 (agents first), D636 (the bulk upload's limits, class a: 20 files a batch to start - 50 later - and one batch at a
time a person until it finishes: "i apporve perffect"), D830 (paid tests answer does-it-work questions: D835's pair);
the lead's D630 (the agents-first redesign: the page uploads and stops, agents settle, the unsure wait on their own
document page), D713 (the triage rule), D836 to D840 (repair 19, round 20, repair 20: no HIGH or MEDIUM left after
repair 20, no round 21 under D458), D835 (the paid bulk pair: 10 of 10, $1.037) and D458 (no questions: decide, do,
record; money, keys and deletion of data stay the owner's). Standing authority (AGENTS.md: build, prove, ship, record);
the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.2's installed revision to the revision)

`44653d9de10b4509b3cfdd25dfc1c0e489ebec35..acd18b7a8ebac82dabc9abef711826876e53506d`: 129 files changed, 34145 insertions(+), 233 deletions(-); first-parent merges #1569 (acd18b7a8, feat/cpt-bulk-upload-20261202, "Bulk upload for CPT Studio (release 4.3 candidate)"), #1568 (a9ccfd92b, docs/cpt-r42-act-report-20261207, "Report release 4.2's install: Dictation Studio live at 44653d9de, two windows"), #1567 (109539d9a, docs/cpt-r42-install-declaration-2-20261207, "Declare release 4.2's second window: Dictation Studio live at 44653d9de (after D759)") and #1566 (696455925, docs/cpt-r42-install-declaration-20261207, "Declare release 4.2's install: Dictation Studio live at 44653d9de") - four, newest first; #1566 and #1567 each the one file docs/foundation/mutations/20261207-cpt-studio-release-4-2-install.md and #1568 the one file docs/deploy-reports/20261207-cpt-studio-44653d9d-release-4-2-install-and-live-check.md; #1569 the other 127 - 75 under cpt-studio/tests/ (+25862 -57), 49 more under cpt-studio/ (+6943 -174: the product, with its API.md, ARCHITECTURE.md, CORE-UX-DESIGN.md and ops/INSTALL.md), docs/foundation/RULINGS.md, docs/foundation/rulings/2026-10-23-cpt-studio-gi.md and .github/workflows/cpt-studio.yml (CI's job timeout 90 -> 160 minutes, nothing that installs) - written from DELTAS-r43.md and `git diff --shortstat 44653d9de10b... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.2 named (DIFF_MERGES: #1566, #1567 and #1568, docs-only, and #1569,
the bulk upload); the deploy diff `cpt-studio/deploy/Dockerfile` alone, comment lines only (nginx unchanged); no
migration (studio 0031, dictation 0006 at both revisions); the requirements two lines, a comment and `pypdf==6.21.4`; the client build
`customer-2026-12-03` -> `customer-2026-12-10`; the worker's stage kinds `code` -> `code, date`; the installer's switch-back
reasons `bulk_date` and `bulk_left_out`.

Revision to install: `acd18b7a8ebac82dabc9abef711826876e53506d`, PR #1569's merge commit on main (the bulk upload at repair 20's head
6b5487c6f8e9f841080079c80a6b8fd4cf85e19c, over main a9ccfd92b3dcb52f4d8c707f482a11a2545bc5a7; its tree repair 20's head's on the install
paths: REPOINT-r43.md). Release 4.2's installed revision, the pair this act replaces:
`44653d9de10b4509b3cfdd25dfc1c0e489ebec35` (installed 2026-12-07, D768: image cpt-studio:44653d9de10b =
sha256:67be05b3d3470016244e41fb9c61aa25c022a73f0df251501202729eeec39faf, its web on 127.0.0.1:9150 behind STAGE_9150;
read before app by pre_app_r43.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9150; anything
else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r43-act-20261212), every phase through /home/claude/cpt-r43-20261211/release/act_r43.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261212-cpt-studio-release-4-3-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision acd18b7a8ebac82dabc9abef711826876e53506d --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r43.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r43.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r43.sh its
own five, a difference a bound stop): act_r43.sh 0a1b8de458097d34, pre_app_r43.sh 5d3f0ac8e66d917d, post_check_r43.sh
c13f828de6b0cf18, baseline_r43.sh b19a29e646be2459, baseline_compare_r43.py 63bffaafda2b042e,
baseline_diff_r43.sh 93b37cd01c547a1c, live_check_r43.py e5a08945b3dca6eb, access_report_r43.sh 29f9c27da05075e1,
flat_credentials_r43.py 4e42ebcd72e265ab, and the reads made around the act, held_check_r43.sh 7d6ffef886936a34,
main_diff_r43.sh 701d0ecd4e67b77f and switchback_read_r43.sh 7e5a18799b11b463; release 4.2's
baseline_r42.sh f700ab1f7d226793, unchanged, run by baseline_r43.sh only at its full sha256 (and the chain under it, each
at its own pin).

Only that paragraph binds the package: act_r43.sh and post_check_r43.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on`.
(The revision's installer's six literals, release 4.2's: release_r43.json six_settings; AUTO_ANSWER off, so no D-F-45 line.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, unchanged: app's line names both modes live again, so the restarted pair keeps Dictation as
it is. No "Dictation access at install:" line - release 4.2's act switched the five practices on, D768, and release 4.3
runs no access act; act_r43.sh and post_check_r43.sh refuse such a line.)

The stages: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.2's, 5939fd71656a... and 994705fe8e61..., deploy/nginx unchanged;
quillmd-cpt holds STAGE_9150 before app, written by release 4.2's app; app's S3 writes STAGE_9151).

## The phases, in order (act_r43.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.2's on 9150).
2. `image` - the revision's image `cpt-studio:acd18b7a8eba`, built as the installer builds it (its requirements layer
   rebuilt: pypdf), on baseline_diff_r43.sh's BASELINE PASS at most 900 s old.
3. `converter` - the revision's converter (sealed, no network), replacing release 4.2's.
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r43.sh, not a phase - PRE-APP PASS) then `app` - `--coding-mode live --authorization-ref
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (nothing pending), the blue/green
   switch 9150 -> 9151, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

Every owner and reviewer of every practice sees "Upload many" in the upload dialog: up to 20 PDF files a batch, one batch
at a time a person until it finishes; each file's date of service read by the coder's own Fable model (read A the text,
read B the page as printed, a referee when they disagree), settled with no person when they agree or the referee is sure,
the file then coded as any upload; a file the reads cannot settle waits on its own document page under "Needs your date"
for a person's one click; Don't code it leaves a file out, Bring it back returns it; the documents list can show "Need
your date" and left-out files. Dictation Studio and every other surface are as before; single uploads are coded as
before, but when several documents wait the coder now takes them practice by practice - the waiting document of the
practice with the fewest being coded first, and inside one practice a single upload before that practice's batch files -
so a single upload can wait behind a newer upload from a quieter practice (release 4.2 took the oldest first: studio/jobs.py
claim_next). Every open page reloads once (client build customer-2026-12-10).

## Cost and time

- At install: no paid send (the act sends nothing; the live check reads one empty list).
- After install, on the owner's Anthropic account, billing off: each batch file's date reads (two, three with the
  referee: about $0.05 a read, about $0.10 a file - D835), then its coding as any upload (about $0.45 to $0.69 a document at
  release 4.2's revision); each document's coding rounds under DOCUMENT_CEILING_USD ($25: the coding stage's ceiling counts
  its coding runs alone - studio.jobs.spent_usd - so the date reads, cents each, come on top); nothing caps the total
  across documents but the batch limit (20 files, one batch at a time a person).
- ACT_MINUTES: 1 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL PASS at
  2026-12-11T16:18:43Z, ACT_MINUTES 1, 47 s on the test copy - measured with the host's build cache WARM: the rehearsal
  builds on the act's own docker host, so the act's image phase is warm too unless the cache is pruned before the window;
  uncached, the pip layer adds about 18 s, PIP_LAYER_SECONDS).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1258 of 1258 passed; summary sha256 7c4b12f2b62001d8` - the lead's run after the package review's repair (D851): tests/run_tests.sh acd18b7a8ebac82dabc9abef711826876e53506d, the revision compared in /opt/meddoc-pro/.worktrees/cpt-bulk-20261202, 2026-12-11T18:01:18Z (the work folder's stamp) to 18:05:41Z (its summary /home/claude/cpt-r43-20261211/release/scratch/test-work-20261211T180118Z/summary.txt, sha256 7c4b12f2b62001d8df1bd98d65ad6a568c436fea5715d67452719189ebed7af9): post_check 129, sim_act 235, rehearsal 194, baseline 37, pre_app 118, live_check 47, log_readers 35, decl 21, derive 63, lists 24, docs 30, act_refusals 37, pre_app_static 23, repoint 16, compare 54, baseline_diff 34, phase 12, flat_credentials 13 and syntax 136 checks, each test exit 0 and every check passed; the run before it, test-work-20261211T175216Z (1257 of 1257, summary sha256 f859700390e6d8ee, PACKAGE-NOTES.md's), differs by one syntax check alone, REPAIR-REVIEW-r43.md's mode - that file written at 17:58:16Z; the mutation batch at the repaired package (17:11Z to 17:52Z): controls 15 of 15 passed, mutants 76 of 77 killed by their own check, each restored sha256-equal, every file of the package unchanged by the run (scratch/mutants-20261211T171132Z/summary.txt, sha256 8d60132fd04cff22; R-MAIN survived, the known limit: TESTS.md, D851); no file of the package modified after 18:01:18Z, and all 70 files of PACKAGE-NOTES.md's sha256 list equal to it (read at this fill)
- CANDIDATE_TREE: main_diff_r43.sh /opt/meddoc-pro/.worktrees/cpt-bulk-20261202 acd18b7a8ebac82dabc9abef711826876e53506d acd18b7a8ebac82dabc9abef711826876e53506d at 2026-12-11T18:57:18Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r43-20261211/release/act/main-diff-r43-20261211T185718Z.console, sha256 f5ade7e87c530d4a) - an identity by design: the candidate, act_r43.sh's CANDIDATE and release_r43.json's, is since repoint_r43.py's move (REPOINT-RECORD-20261211T153747Z.md) the revision itself, PR #1569's merge on main, whose whole tree is repair 20's head 6b5487c6f's; a tree compared with itself proves nothing, so what proves this package's facts at the revision is its own suite run there (PACKAGE_TESTS_RESULT); act_r43.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: D846's argument, decided and recorded (the package's one review checked it: NOTHING FOUND, D848) - repair 20's final full suite on fa75ee2780abf34542f9ccd9fde3d007c99e80e9 passed whole: the lane's harness, /home/claude/cpt-bulk-20261202/repair-20/suite, under suite slot 2, one run, the worktree's changes 0 at its start and its end, each module its own process; 2026-12-11T08:55:28Z to 12:13:12Z, suite exit 0 (logs/launch.txt; logs/suite.summary, sha256 cc8d8ef3927b96e8): 1 Django, 08:55:28Z to 09:25:34Z - 212 modules, 8 workers, fresh databases, each exit 0 OK, Ran 4565 tests (logs/suite-django.summary, c4465daac611737a); 2 the browser modules one at a time with Playwright, 09:25:34Z to 11:47:29Z - 12 modules, 93 tests, each exit 0 OK (logs/suite-browser.summary, 5e65fb44e9e984ef; test_empty_box_browser's one test 1909.9 s, test_dictation_page_browser 14 in 3394.4 s); 3 tests.test_web_process alone, 11:47:29Z to 11:48:46Z - Ran 33, OK; 4 ops serially as the CI script runs it, 11:48:46Z to 11:58:50Z - exit 0, Ran 1495, OK (skipped=2); 5 verification, 11:58:50Z to 11:58:52Z - exit 0, Ran 49, OK; 6 node, 11:58:52Z to 12:08:35Z - app.test.cjs 313 of 313, billing.test.cjs 105 of 105, bulk.test.cjs 428 of 428, dictation.test.cjs 180 of 180, test_walk.cjs with Playwright 177 of 177 and as CI runs it 121 passed of 135 (14 skipped), each exit 0; 7 the CI script's own checks, 12:08:35Z to 12:13:12Z - 20 PASS, 0 FAIL (logs/ci-checks.summary, 67a59b27d287aedf: manage.py check 0, makemigrations --check 0, the identity, release3 and release4 runs, pip_audit no known vulnerabilities). Between that tree and the revision's, one test driver: 6b5487c6f8e9f841080079c80a6b8fd4cf85e19c is fa75ee278 plus cpt-studio/tests/frontend/d820_browser.cjs alone (13 insertions, 1 deletion: D845's test-only hardening of its End-key wait), a file only tests/test_d820_browser.py names, and test_d820_browser passed on 6b5487c6f (Ran 1 test in 861.533 s, OK: /home/claude/cpt-bulk-20261202/lead-verify/r20/rerun2-d820.log, sha256 f3217f873fd5830a, written 13:31:50Z - D845's bk20lv3); the revision's whole tree is 6b5487c6f's (tree df3798fc498c289040c37a9d5ac7ea69fc51f33e at both) - so the suite and that module cover the revision's tree exactly, beside cpt-studio's CI success on 6b5487c6f (attempt 2) and on the revision (CI_CITATION); no second local suite (D846)
- BROWSER_GATE: from the same suite (repair 20's on fa75ee278, whose tree is the revision's but for tests/frontend/d820_browser.cjs: SUITE_RESULT): ops/test_walk.cjs with Playwright, ended 12:07:59Z after 526.5 s, exit 0, `# tests 177 # pass 177 # fail 0 # cancelled 0 # skipped 0 # todo 0` (logs/suite-node-test_walk.cjs.log, sha256 823d813ba3ad60a9; as CI runs it, without Playwright, 121 passed of 135 with 14 skipped - CI's runners skip every browser test); the bulk upload's Chromium modules, each OK with Playwright in the suite's browser phase: test_bulk_layout_browser 09:29:30Z to 09:35:27Z (Ran 1 test in 345.559 s), test_room_browser 10:16:32Z to 10:25:23Z (518.900 s), test_d820_browser 10:25:23Z to 10:40:10Z (874.038 s), test_ax_browser 10:40:10Z to 10:43:30Z (187.906 s) and test_stall_browser 10:43:30Z to 10:46:28Z (164.580 s) (logs/suite-browser.summary and each module's log); test_d820_browser again on 6b5487c6f after its driver's hardening, OK (861.533 s, ended 13:31:50Z: SUITE_RESULT); every browser module of the suite OK, 12 modules and 93 tests
- CI_CITATION: read 2026-12-11T19:00:16Z by full SHA (`gh run list --commit acd18b7a8ebac82dabc9abef711826876e53506d`) and 19:00:17Z by branch main filtered to that SHA - both views identical, nothing on main in flight - and each run's attempt at 19:00:34Z from the runs API (/home/claude/cpt-r43-20261211/lead/fill/reads/r30-ci-by-commit.out to r33-ci-attempts-M.out): cpt-studio (push) completed/success, run 48815511738, attempt 1 (2026-12-11T15:36:45Z to 16:52:03Z; its step of checks, migrations, tests and dependency audit - pip-audit, pypdf 6.21.4 among the pins - success); CI (push) completed/success, run 48815511565, attempt 1 (15:36:45Z to 15:59:42Z; Fresh application tests, Private browser and accessibility and Marketing build each success); secrets-scan (push) completed/success, run 48815511595, attempt 1 (15:36:45Z to 15:37:18Z; TruffleHog success) - no failed attempt on the revision (D849); PR #1569's head 6b5487c6f8e9f841080079c80a6b8fd4cf85e19c, the revision's tree: CI 48793012368 and secrets-scan 48793012369, each pull_request completed/success at attempt 1, and cpt-studio 48793012454 completed/success at attempt 2 (14:32:38Z to 15:33:54Z) - its attempt 1 FAILED (13:32:23Z to 14:29:02Z) on one test, tests.test_second_factor.PendingFailureRaceTests.test_failures_sent_at_once_end_the_sign_in_in_every_copy_of_the_session (AssertionError: 3 != 8; Ran 4666 tests, failures=1, skipped=19: eight threads posting a wrong second factor on one session at once, the runner's Postgres answering deadlock detected to some), the unrelated second-factor race (D845: the bulk diff touches no second-factor code), its failed job re-run once; both attempts named (D686's rule)
- REHEARSAL_RESULT: PASS - `rehearsal_r43.sh all` at the revision (R43_REV=acd18b7a8ebac82dabc9abef711826876e53506d; r0 release 4.2's 44653d9de10b; REHEARSAL_DIR /home/claude/cpt-r43-20261211/rehearsal-2, a fresh folder), 2026-12-11 16:13:32Z to 16:18:43Z, exit 0 (the console's last line `rehearsal all exit 0`), its verdict `REHEARSAL PASS: every GATE line of both logs a PASS - live0, forward, bulk, back and again each passed every gate it writes, no GATE FAIL line; the load lines m, s, b and f every sample 200 (RUNBOOK-r43.md item 3)` (16:18:43Z); its steps `live0: 13 gate(s) passed, 0 failed` (16:15:28Z), `forward: 12 gate(s) passed, 0 failed` (16:16:30Z), `bulk: 7 gate(s) passed, 0 failed` (16:16:48Z), `back: 12 gate(s) passed, 0 failed` (16:17:39Z) and `again: 8 gate(s) passed, 0 failed` (16:18:43Z) - 53 GATE PASS lines across both logs (52 in harness/logs/rh.log; X4's, 16:17:15Z, in logs/rehearsal.log) and no GATE FAIL line (the words occur once, in the verdict's own "no GATE FAIL line"); the load lines each read once, every sample 200 (m 14, s 94, b 114, f 213); the image phase as measured: IMAGE_BUILD_TIME acd18b7a8eba docker build 0.6 s (the whole build step 10.9 s) and with the cache warm again 0.4 s, PIP_LAYER_SECONDS 18; MIGRATE_SECONDS 3.8 s (applied: none); CODING_PAUSE_0 4.8 s; ACT_MINUTES 1 (image 0.6 s, converter 20.8 s, the pre-app reads 3.6 s, app 21.5 s, verify 0.5 s: 47 s on the test copy); release 4.3's six rows 0 before and after app and 2 0 2 2 6 1 after the batch (r43_jobs_date, r43_runs_date, r43_bulk_documents, r43_bulk_states, r43_bulk_events, r43_bulk_rate); the batch's two made-up PDFs each 201 with the session's workspace, both waiting in needs_date within 300 s, nothing sent, the switch-back REFUSED on both (bulk_date) and clear after a person's date for each; DICTATION_AFTER_BACK during-back: web and worker speech_mode disabled, note_mode disabled, no speech engine, no note writer (16:17:37Z: D842 (1)'s limit observed); `all automated steps ran: nothing by hand` (16:18:43Z); the teardown 16:19:16Z (its six containers and its network removed, the cpt-r43-test images kept for item 8's dry run); logs/rehearsal.log sha256 ef6af32c7bf38be2, harness/logs/rh.log sha256 0aa217002e11e097, the console /home/claude/cpt-r43-20261211/rehearsal-all-2-20261211.out sha256 975d91ee8d095bfa; run with rehearsal_r43.sh 2a1d1f06e2b68dd3 and rehearsal_harness_r43.py 38b678b12db39b8d, byte-identical to the package's now (REPAIR-REVIEW-r43.md section 7); no RESULT.md was written - these lines are rehearsal.log's, the harness log's and the console's; D848. The first run (15:47:25Z to 15:52:25Z; REHEARSAL_DIR /home/claude/cpt-r43-20261211/rehearsal, kept as its evidence; console /home/claude/cpt-r43-20261211/rehearsal-all-20261211.out, sha256 fed1e0e0f503f9bf, `rehearsal all exit 1`) ended REHEARSAL STOP on a harness defect, not the release: `GATE FAIL bulk upload b1`, both files 400 - its batch upload sent no workspace - and the gates that need the batch (3 GATE FAIL lines in rehearsal.log and 12 in the harness log; bulk, back and again not passed whole); fixed in the package before the second run (D847)
- PAID_CHECKS_RESULT: D835 (lane A's paid bulk pair, 2026-12-10, at 6990bbca4): SHORT 2 and REALISTIC 8 made-up PDFs, 10
  of 10 right - 9 settled on the true date, the undated one left to a person - no referee asked, $1.037112 of its $12; its date stage
  carried to the revision, AST-identical rather than byte-identical (repoint_r43.py's paid-carry reading at the revision, REPOINT-RECORD-20261211T153747Z.md (sha256 96158b5e13b6ea35): `D835 at 6990bbca40ae against acd18b7a8eba: cpt-studio/studio/dates.py identical; cpt-studio/studio/jobs.py identical; cpt-studio/studio/fable identical; cpt-studio/studio/intake.py identical; bulk.stage_date AST-identical; changed bulk.py functions reached from stage_date: ['date_read_json'] (judged)` - date_read_json's new copy key set only for a left-out document, never one the date stage handles (reading_date: PAID-CHECKS.md); read again at this fill: the four paths git diff --quiet 0 against 6990bbca40ae71130fd724484a60f0b106be3c2b, bulk.stage_date AST-identical, and of the bulk.py functions it reaches only date_read_json changed); coding not re-sent (the coding stage AST-identical to release
  4.2's). D832 is lane B's and not this release's evidence.
- HELD_CHECK_RESULT: held_check_r43.sh 44653d9de10b4509b3cfdd25dfc1c0e489ebec35 acd18b7a8ebac82dabc9abef711826876e53506d at 2026-12-11T18:57:37Z (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-bulk-20261202; held_check_r43.sh 7d6ffef886936a34, the version that ran; its output /home/claude/cpt-r43-20261211/lead/fill/reads/r24-held-check.out, sha256 d484757eb63a5a00), exit 0, its last line `possibly held: 5`: first-parent merges #1569, #1568, #1567 and #1566; 39 runtime files (38 under cpt-studio/); the positive control deploy-prod.sh named by 72 files; 49 declarations and reports naming a runtime file of the range; READ IT docs/foundation/mutations/20261129-quillmd-front-page.md - judged NOT held: it installs the QuillMD front page's own host nginx file (quillfront) and names cpt-studio/ops/install.py only as a file read for its draft and as the source of the quillmd vhost's expected bytes (QUILLMD_VHOST_AFTER), a vhost it never writes and no line of this range touches - no path this act ships; READ IT 20261130-, 20261202- and 20261205-cpt-studio-db-swap-restore.md - judged NOT held: executed ruled acts setting cpt-studio-db's swap limit back to memory.swap.max 0 (docker update, no file written), naming cpt-studio/ops/install.py's db_cgroup_problems and its A3 step as the rule they restore, which no line of this range touches - an effect this act requires, read first at item 8 (RUNBOOK-r43.md, The swap limit); POSSIBLY HELD docs/foundation/mutations/20261207-cpt-studio-release-4-2-install.md (2 of its 7 named revisions not ancestors of the running revision) - judged NOT held: release 4.2's own install declaration, an executed act (installed 2026-12-07, D768) whose effect this act requires and replaces, its two non-ancestors its own document's commits, 4e380efce23ceaba5f727f5afd73ff37aaadb219 (its first version) and 696455925537da41350a351455b7a50a9763fb82 (#1566's merge), each changing that one file under docs/ alone (#1566 and #1567 are two versions of this one path, read as of the revision; RUNBOOK-r43.md item 7 expected them among the READ IT lines); each POSSIBLY HELD or READ IT line judged here, by name; its last line's "possibly held" counts the READ IT lines with them
- MAIN_DIFF (reading 1): main_diff_r43.sh /opt/meddoc-pro/.worktrees/cpt-bulk-20261202 acd18b7a8ebac82dabc9abef711826876e53506d origin/main --fetch at 2026-12-12T02:00:12Z (fetch rc 0; origin/main acd18b7a8ebac82dabc9abef711826876e53506d - main is the revision itself), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r43-20261211/release/act/main-diff-r43-20261212T020012Z.console, sha256 7ca0dcde34d4520b); readings 2 (immediately before merge-pr.sh) and 3 (against the merge commit that lands this declaration) are the lead's at the merge, each recorded with its console in the act report - a 1 at any reading STOPS (RUNBOOK-r43.md item 9)
- OWNER_TOLD: 2026-12-11T18:09:17Z (one message, the last of its turn - its line's stop_reason end_turn; RUNBOOK-r43.md item 5, D853: session b2984a7a-23d8-4d4d-b0d7-db36c615c053's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/b2984a7a-23d8-4d4d-b0d7-db36c615c053.jsonl line 111984, the assistant message uuid fca2338d-c817-415a-9f94-7df7f53a34c3 at 2026-12-11T18:09:17.797Z, 2663 characters (2669 bytes as UTF-8), sha256 e47bc156ef320dc0691b7dacbfc4dda9be6abfd21e4e6c7897cb9a69ef717295)
- OWNER_REPLY: two messages from the owner since the told message, word for word: 2026-12-12T00:50:46Z "report me what is relase what happend to jobs what happen to bulk dictation" (a status question, answered in its turn) and 2026-12-12T00:54:42Z "no for dication you do the testing please with youir whole ai agent dont wait for me do the testing and see the results" (Dictation not switched off; we test it end to end with the real AI - D861) - neither objects to a told item of this act

## Baseline (read-only, `2026-12-12T02:00:10Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r43.sh are binding)

baseline_r43.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r43.sh, baseline_diff_r43.sh and
post_check_r43.sh hold the declared baseline file to this block byte for byte):

    read_at 2026-12-12T02:00:10Z
    transaction_read_only on
    encounters 229
    revisions 230
    source_files 223
    contexts 106
    routing_runs 116
    provider_runs 607
    provider_runs_sent 571
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 2893
    reports 209
    jobs 812
    jobs_active 0
    users 16
    memberships 14
    workspaces 5
    login_attempts 225
    reference_sources 9
    reference_facts 81516
    studio_migrations 31
    studio_migration_last 0031_codinground_specialty_check
    studio_providerexchange 264
    studio_toolcall 173
    studio_findingconfirmation 0
    studio_passagesource 3
    studio_referencepassage 62
    studio_memberanswer 29
    studio_memberanswerrevocation 6
    studio_operatorgrant 2
    studio_operatorrevocation 1
    studio_workerbeat 2
    column studio_clarification.answer_id present
    column studio_decision.modifiers present
    column studio_encounter.client_key present
    column studio_encountercontext.document_date present
    column studio_memberanswer.question present
    column studio_reportartifact.audience present
    member_answers_standing 23
    member_answers_by_value cannot_confirm 17
    member_answers_by_value not_documented 12
    run_participant anthropic appraisal succeeded 4
    run_participant anthropic coding_checker succeeded 158
    run_participant anthropic coding_reader succeeded 158
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic specialty_pages succeeded 2
    run_participant anthropic specialty_text succeeded 2
    run_participant astra independent failed 2
    run_participant astra independent not_sent 1
    run_participant astra independent succeeded 44
    run_participant astra peer_review succeeded 46
    run_participant fable independent succeeded 45
    run_participant fable peer_review failed 1
    run_participant fable peer_review succeeded 41
    credits_sum 4.452079999999999826
    usage_keys anthropic cache_creation,cache_creation_input_tokens,cache_read_input_tokens,fallback_credit,inference_geo,input_tokens,iterations,output_tokens,output_tokens_details,server_tool_use,service_tier,speed
    usage_keys astra input_tokens,input_tokens_details,output_tokens,output_tokens_details,total_tokens
    usage_keys corti creditsConsumed
    usage_keys fable cache_creation,cache_creation_input_tokens,cache_read_input_tokens,inference_geo,input_tokens,output_tokens,output_tokens_details,service_tier,speed
    encounter_state awaiting_answer 8
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 7
    encounter_state no_codes 4
    encounter_state other_specialty 1
    encounter_state ready 119
    encounter_state ready_for_review 8
    encounter_state reviewed 34
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 158
    run anthropic coding_reader succeeded t f 158
    run anthropic interpretation succeeded t f 3
    run anthropic specialty_pages succeeded t f 2
    run anthropic specialty_text succeeded t f 2
    run astra independent failed t f 2
    run astra independent not_sent f f 1
    run astra independent succeeded f t 7
    run astra independent succeeded t f 37
    run astra peer_review succeeded f t 2
    run astra peer_review succeeded t f 44
    run corti primary not_sent f f 4
    run corti primary succeeded f t 13
    run corti primary succeeded t f 81
    run corti second_review succeeded t f 2
    run fable independent succeeded f t 7
    run fable independent succeeded t f 38
    run fable peer_review failed t f 1
    run fable peer_review succeeded f t 2
    run fable peer_review succeeded t f 39
    job analyze succeeded 89
    job appraise succeeded 3
    job assess succeeded 186
    job astra cancelled 3
    job astra succeeded 45
    job astra_peer succeeded 46
    job code failed 1
    job code succeeded 158
    job extract succeeded 90
    job fable cancelled 4
    job fable succeeded 45
    job fable_peer cancelled 1
    job fable_peer succeeded 41
    job interpret succeeded 3
    job predict succeeded 94
    job question succeeded 1
    job review2 succeeded 2
    runs_unreconciled_unknown 0
    runs_reserved_or_sending 0
    last_audit export.created 2026-12-06T01:45:23Z 519287
    account amir human t owner t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-bariatrics human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-bariatrics agent t reviewer t
    account review-agent-neuro agent t reviewer t
    account review-agent-ortho agent t reviewer t
    account review-agent-vein agent t reviewer t
    reference_source cms-hcpcs-modifiers-april2026 cms-hcpcs-modifiers April-2026 383 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-january2026 cms-hcpcs-modifiers January-2026 383 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-july2026 cms-hcpcs-modifiers July-2026 384 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-october2026 cms-hcpcs-modifiers October-2026 384 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-mue-practitioner-2026q1 cms-mue-practitioner 2026-Q1 15060 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q2 cms-mue-practitioner 2026-Q2 15095 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q3 cms-mue-practitioner 2026-Q3 15162 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q4 cms-mue-practitioner 2026-Q4 15212 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-pfs-rvu26d cms-pfs RVU26D 19453 40a09bcd128dd18569a0a01e4fc4cffe
    assessments_by_engine cpt-studio-events@3 6
    assessments_by_engine cpt-studio-validation@10 57
    assessments_by_engine cpt-studio-validation@3 12
    assessments_by_engine cpt-studio-validation@4 46
    assessments_by_engine cpt-studio-validation@5 13
    assessments_by_engine cpt-studio-validation@6 15
    assessments_by_engine cpt-studio-validation@7 8
    assessments_by_engine cpt-studio-validation@8 6
    assessments_by_engine cpt-studio-validation@9 23
    contexts_by_version gemini-context@2 3
    contexts_by_version gi-context@1 12
    contexts_by_version gi-context@2 26
    contexts_by_version gi-context@3 19
    contexts_by_version gi-context@4 35
    contexts_by_version gi-context@5 11
    current_context_by_version gemini-context@2 3
    current_context_by_version gi-context@1 12
    current_context_by_version gi-context@2 24
    current_context_by_version gi-context@3 7
    current_context_by_version gi-context@4 31
    current_context_by_version gi-context@5 11
    current_context_by_version none 141
    routing_by_version gemini-routing@2 3
    routing_by_version gi-routing@10 11
    routing_by_version gi-routing@11 8
    routing_by_version gi-routing@12 11
    routing_by_version gi-routing@3 12
    routing_by_version gi-routing@4 38
    routing_by_version gi-routing@5 7
    routing_by_version gi-routing@6 7
    routing_by_version gi-routing@7 7
    routing_by_version gi-routing@9 12
    studio_eventinventory 3
    studio_interpreterhold 0
    studio_interpreterholdrelease 0
    studio_providerhold 0
    studio_providerholdrelease 0
    column studio_assessment.event_inventory_id present
    column studio_assessment.interpretation present
    column studio_encountercontext.earlier_assessment_id present
    column studio_encountercontext.event_inventory_id present
    column studio_eventinventory.appraisal_run_id present
    jobs_reading appraise succeeded 3
    jobs_reading interpret succeeded 3
    jobs_reading question succeeded 1
    runs_interpreter anthropic appraisal 4
    runs_interpreter anthropic interpretation 3
    assessments_new_path 6
    contexts_new_path 3
    decisions_on_current_assessments approve 52 32
    decisions_on_current_assessments reinstate 1 1
    decisions_on_current_assessments reject 6 6
    decisions_on_current_assessments revoke 2 1
    studio_codinground 159
    studio_codinganswer 21
    studio_codedecision 30
    studio_exportartifact 20
    jobs_code failed 1
    jobs_code succeeded 158
    runs_coding coding_checker succeeded 158
    runs_coding coding_reader succeeded 158
    interpreter_holds_standing 0
    categories 5
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
    workspace bariatrics-weight-loss Bariatrics_(weight_loss) present
    workspace gastroenterology Gastroenterology present
    workspace neurosurgery Neurosurgery present
    workspace orthopedic-surgery Orthopedic_Surgery present
    workspace vascular-surgery-vein Vascular_surgery_(vein) present
    member amir gastroenterology Gastroenterology owner t
    member demo-reviewer gastroenterology Gastroenterology reviewer t
    member kasra gastroenterology Gastroenterology owner t
    member owner gastroenterology Gastroenterology owner t
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest 1099bd90aaaa4fb9e61a00810d81f19faf75ad1767bd61cca1d7aede9edc9b19
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 11
    audit_event answers.recorded 19
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event coding.round_done 158
    audit_event coding.round_failed 1
    audit_event coding.round_queued 159
    audit_event context.changed 17
    audit_event decision.recorded 93
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 229
    audit_event export.created 20
    audit_event member.password_changed 2
    audit_event operator.member_added 3
    audit_event operator.password_reset 2
    audit_event operator.viewed 134
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 296
    audit_event provider.finished 571
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 571
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 2
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 825
    r1_table studio_accessrecordrepeat 31
    r1_table studio_securityevent 12636
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 3
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 140
    encounters_round_state_outside_eight 1
    jobs_code_active 0
    table_rows studio_encounter 229
    table_rows studio_providerrun 607
    table_rows studio_codinground 159
    table_rows studio_accessrecord 825
    table_bytes studio_encounter 286720
    table_bytes studio_providerrun 16719872
    table_bytes studio_codinground 2121728
    table_bytes studio_accessrecord 1122304
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-11T19:12:40Z
    last_maintenance_weekly 2026-12-09T19:05:17Z
    web_db_connections 4
    web_db_connection_ages 1102,1011,494,98
    table_rows studio_codinganswer 21
    table_rows studio_user 16
    table_bytes studio_codinganswer 147456
    table_bytes studio_user 65536
    r3_table studio_diagnosisrelease 3
    r3_table studio_diagnosiscode 294775
    r3_table studio_foundanswer 0
    r3_table studio_foundansweraction 0
    r3_table studio_answerhold 0
    r3_table studio_answerholdrelease 0
    r3_column studio_codinground.diagnoses present
    r3_column studio_codinground.diagnosis_reference present
    r3_column studio_codinground.answer_result present
    r3_column studio_codinground.automatic_from_id present
    r3_column studio_codinganswer.replaces_found_id present
    r3_column studio_codinganswer.chosen_from_id present
    index icd10cm_code_prefix valid:studio_diagnosiscode
    index studio_run_round3 valid:studio_providerrun
    r3_indexes 22
    r3_indexes_invalid 0
    r4_table studio_billingaccount 0
    r4_table studio_billabledocument 0
    r4_table studio_ledgerentry 0
    r4_table studio_monthlybill 0
    r4_table studio_fundsrequest 0
    index studio_funds_request_account valid:studio_fundsrequest
    index studio_ledger_account_bill valid:studio_ledgerentry
    index studio_ledger_account_time valid:studio_ledgerentry
    r4_indexes 23
    r4_indexes_invalid 0
    r4_ledger_reversals 0
    r4_accounts_with_rows 0
    r41_column studio_workspace.added_specialties present
    r41_column studio_codinground.specialty_check present
    r41_column_set studio_workspace.added_specialties 0
    r41_column_set studio_codinground.specialty_check 2
    r41_password_others 34c90021ddc343e041aef92c87869258eed215fefdf467b064a552783c6fd1f5
    r41_password_set owner-vein usable
    r41_password_set review-agent-vein usable
    r41_password_set owner-bariatrics usable
    r41_password_set review-agent-bariatrics usable
    r41_password_change owner-vein t
    r41_password_change review-agent-vein f
    r41_password_change owner-bariatrics t
    r41_password_change review-agent-bariatrics f
    r42_migrations dictation 6
    r42_migration_last dictation 0006_link
    r42_table dictation_audiosegment 0
    r42_table dictation_dictation 0
    r42_table dictation_dictationaccess 5
    r42_table dictation_dictationhold 0
    r42_table dictation_dictationholdrelease 0
    r42_table dictation_dictationjob 0
    r42_table dictation_dictationlink 0
    r42_table dictation_dictationrun 0
    r42_table dictation_notedecision 0
    r42_table dictation_notedraft 0
    r42_table dictation_noteedit 0
    r42_table dictation_notefile 0
    r42_table dictation_notesignature 0
    r42_table dictation_printname 0
    r42_table dictation_transcriptversion 0
    r42_table dictation_vendorcopydeletion 0
    r42_table dictation_vendorcopydeletiondone 0
    r42_content_types dictation 17
    r42_permissions dictation 68
    r42_workspace_id bariatrics-weight-loss 187a392d-29a7-4852-850d-16b61a2eba13
    r42_workspace_id gastroenterology ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8
    r42_workspace_id neurosurgery c19e918c-e640-4a8d-b11a-c27723bc861d
    r42_workspace_id orthopedic-surgery 49680997-2a2e-450b-8140-5109105f95bc
    r42_workspace_id vascular-surgery-vein a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d
    r42_access bariatrics-weight-loss on
    r42_access gastroenterology on
    r42_access neurosurgery on
    r42_access orthopedic-surgery on
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 12583
    r42_security_events dictation.access_set 5
    r42_app_role_super cptstudio t
    r42_indexes dictation 61
    r42_indexes_invalid dictation 0
    r43_jobs_date 0
    r43_runs_date 0
    r43_bulk_documents 0
    r43_bulk_states 0
    r43_bulk_events 0
    r43_bulk_rate 0
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r43.sh holds it before app
and post_check_r43.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:acd18b7a8eba; converter
  replaces release 4.2's converter with the revision's image.
- app: no row of the database moves (no migration, no table, content type, permission or beat row; the stored states
  recomputed, none changed); the containers web and worker replaced 9150 -> 9151; quillmd-cpt's upstream to 9151
  (STAGE_9151); release 4.2's image kept.
- verify: read-only.
- The live check, after the post-check: one member.list access record naming no document (the GI agent's GET /api/bulk)
  and the agent's sign-in and sign-out rows - written after the post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

None. Release 4.3 declares no database delta: the table is empty, so EXPECTED (RUNBOOK-r43.md item 10's awk) is an empty
file and every row of the reading must be unchanged but the set-aside rows.

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r43.py's list, which pre_app_r43.sh,
baseline_diff_r43.sh and post_check_r43.sh all carry - are not compared by number; two more are post_check_r43.sh's
alone: r4_table studio_billingaccount (judged there: 0 with billing off) and dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r43.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r43.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Every other row of the reading is unchanged - release 4.2's
dictation rows and release 4.3's bulk rows (all 0) among them - and the clinical counts - encounters, documents, rounds,
runs, answers, members, accounts, dictations - identical.

## After the install: the live check (ordinary use, not a phase)

After post_check_r43.sh ends `post-check exit 0`: `live_check_r43.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out and its one GET /api/bulk): release 1 to 4.2's standing rows (both hosts' /health/
200 with the revision's digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the
AMA line; /api/session's keys, billing null; the console as the member 404; billing's 404s; the ended session replayed
401; the admin host's rows; Dictation's routes as unknown to the agent and signed out, Permissions-Policy) and the bulk
upload's: the shell naming this tree's bulk.js and bulk.css, each 200 and immutable, and "Upload many"
(uploadManyLink); /api/session with release 4.2's client header 409 client_outdated; /api/bulk signed out as
/api/encounters signed out; /api/bulk as the agent 200, limit 20, needs_date 0, going [], running null, no document.
The live bulk walk is NOT RUN (RUNBOOK-r43.md 11.9).

## The access log, the hour before against the hour after

access_report_r43.sh at S3 + 1 h: by route template, the bulk upload's routes as their own templates; any 5xx of the new
web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; release 4.2's dictation tables, their rows and the five practices'
switches; the speech key's copy and the coder's copy (unread, unrotated); nginx's quillmd vhost and every co-tenant; the
database container; release 4.2's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; PRE-APP PASS before app; verify ok;
post-check exit 0; live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.2's pair serves throughout; the new converter speaks the converter's protocol).
- From app on: `act_r43.sh switch-back` to release 4.2's pair (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r43.sh
  and a recorded decision; quillmd-cpt back to STAGE_9150. Its limits, told to the owner before the commit:
  1. it REFUSES while any batch document touched since app waits for its date or is left out with no round
     (`bulk_date`, `bulk_left_out`), or a date job is open (`open_stage`) - cleared only on release 4.3's web (a person's
     date, a bring-back and a date, the reads settling, a job ending) or by deleting the document (class d, the owner's);
  2. release 4.2's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode) - Dictation Studio shows, nothing is transcribed or written, until a forward
     install;
  3. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept).
- An app that did not end exit 0: rollback-app by hand through the door (it reads the parked pair's image for the bulk
  reasons: R10S-1), the database judged row by row first.

## Known limits

- The bulk upload has no switch: every practice has it once release 4.3 serves.
- Made-up typed PDFs measured (D835): no scanned or handwritten document was paid-checked.
- A batch's work waits in the queue up to a day (BULK_QUEUE_DEADLINE) behind a practice's other work.
- Release 4.2's own limits stand (its act report's Follow-ups).

## What is not claimed

- That the live bulk path works on a real practice's documents: no live batch is made (NOT RUN); the paid evidence is
  made-up PDFs on a test copy.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.

## Stop conditions

Release 4.2's, in release 4.3's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act
under this declaration (After a PRE-APP STOP); an UNEXPECTED line or any exit but 0 in the post-check or the live check
keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the new web in its first hour but /health/ is STOP AND
JUDGE; an objection of the owner's to a told item stops the act before the next phase up to app (after app, the lead
decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge.

## The window

STAY_OFF_FROM Saturday 2026-12-12 02:00Z (Friday 11 December 18:00 Pacific, PST; told as from Friday 18:00 Pacific, Saturday 02:00 UTC, until the owner is told it is finished - nobody using CPT Studio, the owner included, with why: D852, D853; item 8's reading no sooner); WINDOW Saturday 2026-12-12 04:00Z to 05:30Z (Friday 11 December 20:00 to 21:30 Pacific, PST; told as Saturday 12 December 04:00 to 05:30 UTC, which is Friday 11 December 20:00 to 21:30 Pacific, about 1 minute for the switch and about 30 for the checks after it: D852, D853) (about 1 minute, the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-10T19:12:01Z and last_maintenance_weekly 2026-12-09T19:05:17Z (baseline_r43.sh's read-only reading before the told message, read_at 2026-12-11T18:07:37Z: /home/claude/cpt-r43-20261211/lead/baseline-r43-before-told-20261211T180737Z.txt lines 290 and 291, sha256 51203ebc27425d21; read again at item 8): the next daily about Friday 2026-12-11T19:12Z, before the stay-off, and Saturday 2026-12-12T19:12Z, 13 h 42 min after the window's end; the next weekly about Wednesday 2026-12-16T19:05Z (D852); the owner told at 2026-12-11T18:09:17Z (one message, the last of its turn - its line's stop_reason end_turn; RUNBOOK-r43.md item 5, D853: session b2984a7a-23d8-4d4d-b0d7-db36c615c053's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/b2984a7a-23d8-4d4d-b0d7-db36c615c053.jsonl line 111984, the assistant message uuid fca2338d-c817-415a-9f94-7df7f53a34c3 at 2026-12-11T18:09:17.797Z, 2663 characters (2669 bytes as UTF-8), sha256 e47bc156ef320dc0691b7dacbfc4dda9be6abfd21e4e6c7897cb9a69ef717295); no changing phase up to app starts after the
window's end.
