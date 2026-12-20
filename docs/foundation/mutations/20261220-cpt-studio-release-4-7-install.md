# Prospective declaration: CPT Studio release 4.7 (c5ff09f6387e to 09dee0ef3f3b), the quote check on pages with no text layer, the section words, the document quotes shown as written and the ICD-10-CM Index given to the checker (slices 1 and 2) - blue/green over release 4.6 with the site kept online: no migration, no new package, no provisioning, the quote check's switch written on by the installer (QUOTE_CHECK), no nginx change, billing off, Dictation as release 4.6 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261220-cpt-studio-release-4-7-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name in
double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r47.sh refuses the committed
declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act checkout in
parentheses, the package as run, the feature, coding-figure, worker-memory, billing and payment lines (no approval line:
billing is off), the three Dictation lines (and NO access line: release 4.7 runs no access act), the stages, the Baseline
block, the database container's line below it and the deltas table (NO row: release 4.7 declares no database delta) - are
read by act_r47.sh, pre_app_r47.sh, baseline_diff_r47.sh, post_check_r47.sh and live_check_r47.py in exactly these forms.
Written from release 4.6's committed declaration (docs/foundation/mutations/20261219-cpt-studio-release-4-6-install.md),
its eyes provisioning taken out; the draft's own consistency is held by tests/t_decl_r47.py and tests/t_docs_r47.py. The
package was derived at release 4.7's release branch's provisional head, M0 = 5d36d7176f35 (after its merge of the
doc-quotes repair, cd9f2935: D1160-D1163); repoint_r47.py moves it to the release PR's merge commit on main, from which the
revision's two placeholders are filled (PLACEHOLDERS.md). -->

Authority: the owner's D1071 ("buse AI": the AI check of quotes on pages with no text layer) and his D1079 and D1082 (no
accuracy risk), release 4.7's rulings recorded before any code (docs/foundation/rulings/2026-12-18-cpt-studio-release-4-7.md:
R47-1 to R47-9; R47-8 not shipped, its dated correction appended: D1159 R47ID-3), the lead's D1147 (release 4.7 merged with
release 4.6, R47B-CLIN-1 repaired), D1148 (the owner's vendor rule: "ok i jsut dont want customer or ppl knmwo whatagent we
are use" - verified document quotes shown as written, everything CPT Studio writes still filtered), D1153 (the section
words), D1154 and D1160 (the document quotes and their repair), D1149 and D1158 (the ICD-10-CM Index: slices 1 and 2 ship,
the descent removed), D1157 (the owner's "ok do it": one release, one act), D1159 (release 4.7's one refutation: ten LOW,
no repair), D1139-D1146 (release 4.6 and the eyes category installed and live) and D458 (no questions: decide, do,
record; money, keys and deletion of data stay the owner's). Standing authority (AGENTS.md: build, prove, ship, record); the
ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.6's installed revision to the revision)

`c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b..09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5`: 76 files changed, 86251 insertions(+), 3378 deletions(-) - 71 under cpt-studio/, 4 under docs/ and scripts/ci/verify-cpt-studio.sh (git diff --shortstat with the credential classes excluded, the same figure with none excluded; the mechanism controlled: one exclusion more, of **/*.md, reads 68 files - read at this fill); first-parent merges #1587 (09dee0ef3, feat/cpt-r47-release-20261220, release 4.7: 74 files changed, 84709 insertions(+), 3378 deletions(-), 71 under cpt-studio/, 2 under docs/ and the CI script), #1586 (fb891bc94, docs/cpt-r46-act-report-20261219: 1 file changed, 573 insertions(+)) and #1585 (2a9ff087c, docs/cpt-r46-declaration-20261219: 1 file changed, 969 insertions(+)); release_r47.json re-derived at the revision by repoint_r47.py --final (REPOINT-RECORD-20261220T120921Z.md, every check ok, 0 install paths moved since M0; release_r47.json sha256 8b0d4e278bfbc14c): no migration pending (studio 0032_codinground_page_facts, dictation 0007_choose_mode); requirements.txt, requirements.in and requirements-dev unchanged; the Dockerfile and deploy/ byte for byte release 4.6's; the installer moving by the quote check's switch alone (FEATURE_SETTINGS_ENV, QUOTE_CHECK, feature_settings_env, runtime_env: QUOTE_CHECK on, the seventh feature setting), its coding figures (8 documents at once, 25 US dollars) and the worker's memory cap (2560m, swap equal) release 4.6's; one new run purpose, quote_check, and one new audit event, quotes.checked; no new model, table, state, job kind, hold reason, template or route; the client build customer-2026-12-16 -> customer-2026-12-18; app.js, styles.css and dictation.js the static files moved (STATIC_HASHES); the ICD-10-CM Index's compiled pins, its tables unchanged, the descent absent - written from DELTAS-r47.md and `git diff --shortstat c5ff09f6387e... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.6 named (DIFF_MERGES: the docs merges #1585 and #1586 - release
4.6's declaration and its act report - outside cpt-studio/, the door and the co-tenant check, so nothing of them is
built or installed by this act -, and release 4.7's own release PR, feat/cpt-r47-release-20261220: ONE declaration for its
four changes); the deploy diff none (deploy/ and the Dockerfile unchanged since release 4.6); NO migration (studio stays at
0032_codinground_page_facts, dictation at 0007_choose_mode: release_r47.json migrations.pending []); requirements.txt,
requirements.in and requirements-dev.* unchanged; the installer release 4.6's but for the quote check's switch
(QUOTE_CHECK = 'on', FEATURE_SETTINGS_ENV's seventh entry, R47-7), its documents at once (8) and its worker's memory cap
(2560m) release 4.6's; the client build moved (`customer-2026-12-16` -> `customer-2026-12-18`: a page of release 4.6 left
open is told to reload); app.js, styles.css and dictation.js moved, bulk.js, bulk.css and dictation.css not; no route,
job kind, state, template or hold reason added - one run purpose added, `quote_check` (R47-5), and one audit kind,
`quotes.checked`; the worker's stage kinds unchanged (`code, date`); the coder's ICD-10-on requests changed by the section
words' one sentence and the checker's official block by the Index lines (D1153, D1149); every quote verified as the
document's own text shown as written (D1148, D1154, D1160: display only).

Revision to install: `09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5`, the merge commit on main of release 4.7's release branch
(feat/cpt-r47-release-20261220, at the final head 8e937a1b7834c1e1ddf1f8cdafe56bc77e2df92f: release 4.7's quote check, the section words, the
document quotes and their repair, the ICD-10-CM Index's slices 1 and 2 - its tree the final head's on the install paths:
REPOINT-r47.md). Release 4.6's installed revision, the pair this act replaces: `c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b`
(installed 2026-12-19, D1139-D1146: image cpt-studio:c5ff09f6387e =
sha256:507327216412241cb9af1f62fb6b1386ae928d6423019a3ada3a30df64fb7c00, its web on 127.0.0.1:9151 behind STAGE_9151
since its own app's blue/green switch, 9150 -> 9151, D1143; read before app by pre_app_r47.sh: the running web's and
worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r47-act-20261220), every phase through /home/claude/cpt-r47-act-20261220/release/act_r47.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261220-cpt-studio-release-4-7-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r47.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r47.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r47.sh its
own four, a difference a bound stop): act_r47.sh f2ed8887a4cac8e7, pre_app_r47.sh d2eeda5a6f1ddaf0, post_check_r47.sh
68f447fd939f0e0e, baseline_r47.sh b32709a6140a9f1e, baseline_compare_r47.py decd2844c6d287e0,
baseline_diff_r47.sh 0581d70bdb8c5809, live_check_r47.py 873102404d5c9e4f, access_report_r47.sh 35c1aa71df017e7c,
and the reads made around the act, held_check_r47.sh 13224114a64c6201, main_diff_r47.sh 0b4d97eac9e93ecd and
switchback_read_r47.sh 8d7e76ef436121d9; release 4.6's baseline_r46.sh 0089013f5c3ad21e, unchanged, run by
baseline_r47.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r47.sh and post_check_r47.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r47.md
item 6): it stands in no binding paragraph of release 4.7 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 4.6's six and the quote check's switch, R47-7: release_r47.json
seven_settings; AUTO_ANSWER off, so no D-F-45 line; neither check's effort given, each the coder's. No setting,
environment name or installer argument switches the section words, the document quotes or the Index.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 4.6's, unmoved: release 4.6's act gave its pair the installer's own INSTALLED_FIGURES, 8 documents at once, and
the settings' 25 US dollars a document (R46-C, the lead's D1086; D1143), and the revision's installer gives every
container it starts the same - the web, the worker, each one-shot, and a switch-back's earlier pair alike. Read from
release_r47.json coding_figures - each revision's own coding_figures run on its own settings - and held: pre_app_r47.sh
to the running web's and worker's environment before app, post_check_r47.sh to app's receipt's coding.figures and both
containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354560`.
Worker memory at install: `memory=2684354560 memory_swap=2684354560`.
(Release 4.6's, unmoved: its repair round 2 raised the worker container's memory cap to 2560m with its swap equal (the
lead's D1097: hardening gives --memory-swap the memory, so no swap), its act started its worker so (D1143), and the
revision's installer keeps WORKER_LIMITS ('2560m', 256, '1g') - derive_release_r47.py refuses any move of it, at M0 and at
the repoint's --final. The Index adds about 96 MB a release in the worker, inside that cap (D1149). Held: pre_app_r47.sh the
running worker to the line before app, post_check_r47.sh the worker app starts to the line at install, decl_precheck_r47.sh
both lines to release_r47.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 4.6, unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 4.2's act switched the five
practices on, D768, and release 4.7 runs no access act; act_r47.sh and post_check_r47.sh refuse such a line. The
workspaces with no Dictation switch row - the second bariatrics workspace and the eyes practice's, made by release 4.6's
act - stay off: the owner's to ask for, unchanged here.)

The stages: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.6's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 4.6; quillmd-cpt holds STAGE_9151 before app, written by release 4.6's own app at its S3, 2026-12-19 20:36:53Z,
D1143; app's S3 writes STAGE_9150).

## The phases, in order (act_r47.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.6's on 9151).
2. `image` - the revision's image `cpt-studio:09dee0ef3f3b`, built as the installer builds it, on baseline_diff_r47.sh's
   BASELINE PASS at most 900 s old. Its requirements are release 4.6's, so its requirements (pip) layer is a cache hit
   only if release 4.6's act-built layer survived (COPY's key is the file's bytes and mode), else it is built again from
   the same pins - pip install against PyPI, WITH the network. About 16 s for that layer: the
   rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which).
3. `converter` - the revision's converter (sealed, no network), replacing release 4.6's.
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r47.sh, not a phase - PRE-APP PASS: NO migration pending; the serving pair's coding figures and its worker's
   memory cap the lines before) then `app` - `--coding-mode live --authorization-ref
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies nothing), the blue/green
   switch 9151 -> 9150, the new pair given the installer's seven feature settings (the quote check's switch on among them),
   8 documents at once and its worker the 2560m cap, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

In CPT Studio, every practice:
- the quote check (R47-1 to R47-7; the owner's D1071), with the installer's switch on: when a line is uncited and every
  quote it gives comes from a page with no text layer (a scan, a photo or drawn text), one second reading of those quotes
  from the page images, per coding round; each quote shows what that reading found - "Second reading of the page image:
  on the page", "on the page in other words", "not on the page", "unreadable here" or "not made" - in the viewer and in
  the Quoted passages panel; a ready line moves to "Needs your review" unless every one of its quotes was read on its page;
  no code, unit, modifier or quote is changed, and a round never fails for it. It is a second reading of the page image,
  never a match with the file (R47-6);
- the document quotes (the owner's D1148): a quote CPT Studio verified as the document's own text is shown exactly as the
  document has it - "organ of Corti", "Dr. Claude Martin", "AstraZeneca", "GEMINI trial" - on the page, in the API, in
  record.json, in the physician PDF and in the exports; every other quote, and everything CPT Studio or a model writes,
  still passes the vendor-name filter: no customer learns which AI vendor or model CPT Studio uses;
- the section words (D1153) and the ICD-10-CM Index (D1149, slices 1 and 2): nothing new on the page - the reader and the
  checker are told not to start a line with a section word, and the checker is given each listed code's Index lines as
  facts (ICD10=checker, live's for every category);
- every open page told to reload once (the client build moves: release 4.6's page meets the 409 and reloads into release
  4.7's page).
Dictation Studio is unchanged. The operator's console names the quote check's runs ("Quote check (page images)") and its
step events ("Quotes read again from the page images"), and the round card a "Quote check" row.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account (D1062-D1069), billing off: the quote check is one more send in a
  round with an uncited line quoted from a picture or drawn-text page, gated by the document's ceiling at its own send and
  counted on the Spending page (R47-5); the Index adds about $0.02-0.06 to a round's checker request (D1158); the section
  words and the document quotes send nothing new. The paid evidence, each claim held to its ledger by kind, is
  PAID-CHECKS.md's (release 4.7's three paid tests at the release head: PAID_CHECKS_RESULT).
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1593 of 1593 passed; summary sha256 4c99efb1d12d79df` - the whole runner at the revision, nothing beside it: tests/run_tests.sh 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 /opt/meddoc-pro/.worktrees/cpt-r47-release-20261220, after the repoint's --apply (REPOINT-RECORD-20261220T120921Z.md, every check ok) and derive/sha_list_r47.py (/home/claude/cpt-r47-act-20261220/release/scratch/test-work-20261220T120926Z/summary.txt, sha256 4c99efb1d12d79df59fea69821bea723df54acb5bd0233d9370319328ed67e28; its console /home/claude/cpt-r47-act-20261220/build/repoint-lead/run-tests-rev.log, sha256 45c050aa523a2407, ending in that summary line): every test exit 0 and every check passed, the repoint tests' throwaway repository among them (repoint 22 of 22, repoint_apply 17 of 17); then the mutation batch on the revision, alone (tests/run_mutants.sh 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 /opt/meddoc-pro/.worktrees/cpt-r47-release-20261220, 12:22Z to 13:09Z, the R-* mutants' throwaway repositories among it): controls 22 of 22 passed, mutants 133 of 133 killed by their own check, each restored sha256-equal, every file of the package unchanged by the run (/home/claude/cpt-r47-act-20261220/release/scratch/mutants-20261220T122237Z/summary.txt, sha256 f65c3b3245294e71; D1181) - the package review's repair (STOP47-1, DECL-SB-1, DECL-SB-2, DECL-PC-1) inside both runs (D1177)
- CANDIDATE_TREE: main_diff_r47.sh /opt/meddoc-pro/.worktrees/cpt-r47-release-20261220 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 at 2026-12-20T13:09:27Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r47-act-20261220/release/act/main-diff-r47-20261220T130927Z.console, sha256 8ae0d80d6ce38af0; main_diff_r47.sh 0b4d97eac9e93ecd, its sha256 list row) - an identity by design: the candidate - act_r47.sh's CANDIDATE, release_r47.json's candidate and derive_r47.py's HEAD - is since repoint_r47.py's move (REPOINT-RECORD-20261220T120921Z.md) the revision itself, whose tree 2d2bd5d644fe0247a15144512b3744e8ba3b438b is the final head 8e937a1b7's (git rev-parse at this fill); a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r47.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the final full suite at the release head 5d36d7176f356365931f61c821533540d26c524d (M0, D1161 (a): the descendant of 16f27c7722e5's killed run), tree 3b1b1309a1c30436c3939b1d297000f65b345470, whose cpt-studio/ is the revision's byte for byte (git diff --name-only 5d36d7176f35 09dee0ef3f3b -- cpt-studio empty at this fill; the revision adds over M0 only the CI script's renamed list entry, ee0bf788, and one RULINGS.md row, 8e937a1b), so no test file differs and none is re-run for the tree: the release worktree's suite under the slot, its changes 0 at its start and its end (with ignored files 0), 2026-12-20T05:35:18Z to 10:29:03Z (/home/claude/cpt-r47-release-20261220/suite-final/logs/suite.summary, sha256 13d52e7439febea3): 1 Django - 266 of 266 modules exit 0, 8 workers, fresh databases (django.summary, sha256 dba6f60f52fbf360); 2 tests.test_web_process alone - Ran 36, OK (webprocess.summary, sha256 ffc2e9ea27045702); 3 ops serially as the CI script runs it - Ran 1505, OK (skipped=2); 4 verification - Ran 57, OK; 5 node - app.test.cjs 323 of 323, billing.test.cjs 105 of 105, dictation.test.cjs 258 of 258, bulk.test.cjs 428 of 428, test_walk.cjs with Playwright 179 of 179 and as CI runs it 123 passed of 137 (14 skipped), each exit 0; 6 the twelve browser modules one at a time with Playwright, 06:36:09Z to 10:23:23Z - 12 of 12 OK (BROWSER_GATE); 7 the CI script's own checks, 10:23:24Z to 10:29:02Z - 19 PASS, 1 FAIL (ci-checks.summary, sha256 4ba048cf2fea4bc4): release-3's pin list still named a test 4.7 had renamed (StopSignalTests.test_the_stale_seconds_cover_a_rounds_seven_sends: `ERROR ... _FailedTest`, FAILED (errors=1), every other pin ok) - the list repaired in ee0bf788 (the CI script names the new test, ..._sends_with_the_quote_check_off_and_on) and the three CI checks re-run at 8e937a1b with the CI script's own lists and judging functions: identity Ran 28 OK, release-3 Ran 418 OK (the old name absent), release-4 Ran 40 OK, each PASS (/home/claude/cpt-r47-release-20261220/suite-final/rerun-ci-8e937a1b/: ci-identity.log 6288684ab255d0dc, ci-release3.log c041381714ada4a4, ci-release4.log f95654cf9ebfbb45; D1176); pip_audit not run locally (no network) - CI runs it; and CI on PR #1587's head 8e937a1b and on the merge commit (CI_CITATION), cpt-studio's run among them
- BROWSER_GATE: from the final full suite at 5d36d7176f35 (SUITE_RESULT; its cpt-studio/ the revision's), the run that made each: ops/test_walk.cjs with Playwright (a short TMPDIR, D1147 (c)), ended 06:35:32Z, exit 0, `# tests 179 # pass 179 # fail 0 # cancelled 0 # skipped 0 # todo 0` (node-test_walk-playwright.log, sha256 4445f145ad0357df; as CI runs it, without Playwright, 123 passed of 137 with 14 skipped - CI's runners skip every browser test: node-test_walk-ci.log, sha256 714842d0644ad043); the Chromium modules one at a time with Playwright in the suite's browser phase (browser.summary, sha256 fecc0f82897470f1), twelve OK, each exit 0, 06:36:09Z to 10:23:23Z: tests.test_lists (Ran 64), test_session_news (5), test_dictation_walk (3), test_dictation_page_browser (33, 8263.490 s), test_ax_browser, test_bulk_layout_browser, test_d820_browser, test_empty_box_browser, test_hold_browser, test_redraw_browser, test_room_browser and test_stall_browser (1 each) - none crashed by a transient, so none was re-run alone for one; every OK line one this run made
- CI_CITATION: read 2026-12-20T14:20:09Z by full SHA (09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5; gh run view, headSha checked) and by branch main (gh run list --branch main), both views the same three runs, each completed/success on that SHA, nothing in flight on main - the lead's read (/home/claude/cpt-r47-act-20261220/lead/ci/ci-citation-09dee0ef.txt, sha256 784deb9a4cc3588f): CI (push) run 50623037914 (2026-12-20T12:07:52Z to 12:33:02Z); secrets-scan (push) run 50623037893 (12:07:52Z to 12:08:26Z); cpt-studio (push) run 50623037916 (12:07:52Z to 14:13:44Z); PR #1587's runs on its head 8e937a1b - CI, secrets-scan and cpt-studio - green before it merged, main's all completed; merged by bash scripts/merge-pr.sh 1587 at 12:07:50Z (D1179)
- REHEARSAL_RESULT: PASS - `rehearsal_r47.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r47-act-20261220/rehearsal-1; the lead's run, D1181, D1182) after its selftest (13:09:37Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called), 2026-12-20 13:09:42Z to 13:14:57Z, exit 0: REHEARSAL PASS - every GATE line of both logs a PASS, 70 GATE PASS in the harness log and 1 in rehearsal.log, 0 GATE FAIL in either; its steps live0 13, forward 22, bulk 8, back 15 and again 12 gates passed, 0 failed (no provision step: release 4.7 provisions nothing); the load lines m 14, s 93, b 113 and f 214, every sample 200; PIP_LAYER_SECONDS 09dee0ef3f3b: 16 cached; IMAGE_BUILD_TIME 09dee0ef3f3b: docker build 4.6 s; ACT_MINUTES 2 (67 s: image 4.6 s, the pip layer's 16 s added, converter 20.7 s, pre-app reads 4.2 s, app 21.1 s, verify 0.5 s); the teardown at 13:15:37Z (containers and network cpt-r47-rh-* removed; the images cpt-r47-test:* kept, item 8's DRY_IMAGE among them); /home/claude/cpt-r47-act-20261220/rehearsal-1/RESULT.md (sha256 5a015ddf0424a9e1, written by the lead from its two logs), logs/rehearsal.log sha256 518b148a3fa7b52b and harness/logs/rh.log sha256 05c23be5e7f15c36, each equal at this fill; the package has not changed since the run (the repoint of 12:09Z was the last change)
- PAID_CHECKS_RESULT: PASS at 5d36d7176f356365931f61c821533540d26c524d, the release head the three paid tests were pinned at, with one failure judged a recorded limit: the quote check 6 of 6 EXACT ($5.050712, D1164); the ICD-10-CM Index given to the checker, slices 1 and 2, 6 of 6 coded right by the lead's hand reading ($4.495240, D1169); the eyes copy's e1-e4 3 of 4, e2 the pre-existing section-reader hold after END - safe, not repaired in release 4.7, its own item (D1167, D1179); SECTIONS_UNREAD 1 of 16 paid documents at release 4.7's head, 2 of 14 before - $12.994272 in all, on the funded account, each claim read by hand from its ledger by kind. The carry to the revision: 09dee0ef's tree is the release head's on the install paths (repoint_r47.py's check: 0 install paths moved since M0), so every request the paid tests sent is the revision's own. Such a test cannot show: a real doctor's document (every document made up); live (test copies, never live's database, worker or files); a rate (each document sent once). - one paragraph, written once the three results above are read: each test's pairs, its documents' (release 4.7's three paid tests at the release head: 4.7's probe copy -
  the quote check, the document quotes and the section words -, the ICD-10 probe copy - the Index, slices 1 and 2 - and
  the eyes copy's e1 to e4 - the section words' changed piece; PAID-CHECKS.md holds each claim to its ledger by kind)
- HELD_CHECK_RESULT: held_check_r47.sh c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 at 2026-12-20T14:18:08Z, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-r47-release-20261220, at the revision; held_check_r47.sh 13224114a64c6201, its sha256 list row; its output /home/claude/cpt-r47-act-20261220/release/act/held-check-20261220T141808Z.txt, sha256 f16bcf3d3474c707, 60 lines, its stderr empty), exit 0, its last line `possibly held: 4`: first-parent merges #1587 #1586 #1585; 29 runtime files (28 under cpt-studio/, and scripts/ci/verify-cpt-studio.sh); the positive control deploy-prod.sh named by 76 files; 55 declarations and reports naming a runtime file of the range - 13 reports and 38 declarations each with every named revision an ancestor of the running revision (release 4.6's own install declaration 7 of 7: an executed act), and 4 READ IT lines, each judged by name and NOT HELD, for releases 4.3's to 4.6's reasons, which still hold: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done) and the cpt-studio database swap-limit restores of 2026-11-30, 2026-12-02 and 2026-12-05 (the database container's limits, no revision, each done) - this range's installer change touches neither (git diff c5ff09f6 09dee0ef -- cpt-studio/ops/install.py, +26/-12: no line naming QUILLMD_VHOST, db_cgroup or swap)
- MAIN_DIFF (reading 1): main_diff_r47.sh /opt/meddoc-pro/.worktrees/cpt-r47-release-20261220 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 origin/main --fetch at 2026-12-20T14:25:38Z (origin/main 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 - main is the revision itself), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r47-act-20261220/release/act/main-diff-r47-20261220T142538Z.console, sha256 377690d92d3490ea)
- OWNER_TOLD: 2026-12-20T13:16:49Z - one told message, one message and the last of its turn (its record's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r47.md item 5; D1182), in session 3cf021ff-a1ff-425a-a77b-ce8943c187b4's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/3cf021ff-a1ff-425a-a77b-ce8943c187b4.jsonl, line 6723, at 2026-12-20T13:16:49.008Z: 2145 characters (2149 bytes as UTF-8), sha256 ba4f8b30a7816b096100f2e73eea02924103088bca26f404f417e54c8abca3da; its text kept at /home/claude/cpt-lead-20261220/pending/told-r47/told-1.md (0600), byte for byte the sent text plus one final newline (2150 bytes, sha256 a30404a00962cd1001d8079a51190d4cb599a7fa4c17983e063022f5097f42a9) - what installs (the quote check on pictures, scans and drawn text, holding a line for review unless every quote is found, no code changed; the document quotes shown exactly as written, everything CPT Studio writes still filtered so no customer learns the AI vendor; the section words; the official ICD-10 Index lines for the second check, the fuller Index step waiting for its redesign); when (Sunday 20 December 2026, 14:45-16:45 UTC, 06:45-08:45 Pacific, about 2 minutes, the site online); the stay-off from 14:00 UTC (06:00 Pacific); one reload; the money (nothing at install, billing off; the check's one more request on picture-quoted rounds, the Index a few cents a round, the live check no AI request, about $13 of paid tests); synthetic-only and no live walk; the switch-back and its limits (Dictation Studio showing but sending nothing, the quote check's runs out of 4.6's Spending figures, a held line staying "Needs your review" without its second reading, an Index-given round going on only when a person resumes it, verified quotes filtered again, one reload); nothing needed from him - no key, login, money or deletion
- OWNER_REPLY: none - no message from the owner after the told message (line 6723, 2026-12-20T13:16:49Z) in the transcript read through line 7326 at this fill (the reader positive-controlled: from line 1 it reads the owner's four messages of the session)

## Baseline (read-only, `2026-12-20T14:25:35Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r47.sh are binding)

baseline_r47.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r47.sh, baseline_diff_r47.sh and
post_check_r47.sh hold the declared baseline file to this block byte for byte). Its chain, release 4.6's baseline_r46.sh,
and baseline_r47.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912,
exit 0: release 4.5's act report - its before-told reading read max and nothing judged it):

    read_at 2026-12-20T14:25:35Z
    transaction_read_only on
    encounters 240
    revisions 241
    source_files 234
    contexts 106
    routing_runs 116
    provider_runs 663
    provider_runs_sent 627
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 3210
    reports 209
    jobs 844
    jobs_active 0
    users 21
    memberships 19
    workspaces 9
    login_attempts 259
    reference_sources 9
    reference_facts 81516
    studio_migrations 32
    studio_migration_last 0032_codinground_page_facts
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
    run_participant anthropic coding_checker succeeded 172
    run_participant anthropic coding_reader succeeded 172
    run_participant anthropic date_reader succeeded 1
    run_participant anthropic date_viewer succeeded 1
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic specialty_pages succeeded 13
    run_participant anthropic specialty_ref succeeded 4
    run_participant anthropic specialty_text succeeded 13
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
    encounter_state awaiting_answer 11
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 9
    encounter_state no_codes 4
    encounter_state other_specialty 2
    encounter_state ready 123
    encounter_state ready_for_review 8
    encounter_state reviewed 35
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 172
    run anthropic coding_reader succeeded t f 172
    run anthropic date_reader succeeded t f 1
    run anthropic date_viewer succeeded t f 1
    run anthropic interpretation succeeded t f 3
    run anthropic specialty_pages succeeded t f 13
    run anthropic specialty_ref succeeded t f 4
    run anthropic specialty_text succeeded t f 13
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
    job code failed 18
    job code succeeded 172
    job date succeeded 1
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
    last_audit coding.round_done 2026-12-19T20:49:57Z 63339
    account amir human t owner t
    account ara human t reviewer t
    account brose human t reviewer t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-bariatrics human t owner t
    account owner-eyes human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account penayati human t reviewer t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-bariatrics agent t reviewer t
    account review-agent-eyes agent t reviewer t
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
    current_context_by_version none 152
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
    studio_codinground 190
    studio_codinganswer 29
    studio_codedecision 40
    studio_exportartifact 22
    jobs_code failed 18
    jobs_code succeeded 172
    runs_coding coding_checker succeeded 172
    runs_coding coding_reader succeeded 172
    interpreter_holds_standing 0
    categories 6
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category ophthalmology-eyes fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
    workspace bariatrics-weight-loss Bariatrics_(weight_loss) present
    workspace bariatrics-weight-loss West_Medical present
    workspace gastroenterology Gastroenterology present
    workspace gastroenterology Gastroenterology_Associates_of_Beverly_Hills present
    workspace neurosurgery Neurosurgery present
    workspace ophthalmology-eyes Ophthalmology_(eyes) present
    workspace orthopedic-surgery NeuroSpine present
    workspace orthopedic-surgery Orthopedic_Surgery present
    workspace vascular-surgery-vein Vascular_surgery_(vein) present
    member amir gastroenterology Gastroenterology owner t
    member ara bariatrics-weight-loss West_Medical reviewer t
    member brose orthopedic-surgery NeuroSpine reviewer t
    member demo-reviewer gastroenterology Gastroenterology reviewer t
    member kasra gastroenterology Gastroenterology owner t
    member owner gastroenterology Gastroenterology owner t
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner t
    member owner-eyes ophthalmology-eyes Ophthalmology_(eyes) owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member penayati gastroenterology Gastroenterology_Associates_of_Beverly_Hills reviewer t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-eyes ophthalmology-eyes Ophthalmology_(eyes) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest 82bacb8f7a39cde8dfb2f3e77b042b2b873411b0ef08c158ad424f769063f2a0
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 13
    audit_event answers.recorded 23
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event bulk.date_queued 1
    audit_event bulk.file_sent 1
    audit_event coding.round_done 172
    audit_event coding.round_failed 18
    audit_event coding.round_queued 190
    audit_event context.changed 17
    audit_event decision.recorded 103
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 240
    audit_event encounter.service_date_corrected 2
    audit_event encounter.service_date_needed 1
    audit_event encounter.service_date_read 1
    audit_event export.created 22
    audit_event export.reused 2
    audit_event member.password_changed 5
    audit_event operator.member_added 6
    audit_event operator.password_reset 2
    audit_event operator.specialty_added 2
    audit_event operator.viewed 134
    audit_event operator.workspace_created 3
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.count_failed 12
    audit_event provider.counting 364
    audit_event provider.finished 627
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 627
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 13
    audit_event specialty.code_it 4
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 1211
    r1_table studio_accessrecordrepeat 74
    r1_table studio_securityevent 37044
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 26
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 151
    encounters_round_state_outside_eight 2
    jobs_code_active 0
    table_rows studio_encounter 240
    table_rows studio_providerrun 663
    table_rows studio_codinground 190
    table_rows studio_accessrecord 1211
    table_bytes studio_encounter 303104
    table_bytes studio_providerrun 19070976
    table_bytes studio_codinground 2301952
    table_bytes studio_accessrecord 1572864
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-19T19:15:19Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 1325,1295,899,778
    table_rows studio_codinganswer 29
    table_rows studio_user 21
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
    r41_column_set studio_workspace.added_specialties 2
    r41_column_set studio_codinground.specialty_check 17
    r41_password_others 1b8e3d43ef33da24f04793704ec9c900a6909ff1eac4a1e835c535d2d4300a54
    r41_password_set owner-vein usable
    r41_password_set review-agent-vein usable
    r41_password_set owner-bariatrics usable
    r41_password_set review-agent-bariatrics usable
    r41_password_change owner-vein t
    r41_password_change review-agent-vein f
    r41_password_change owner-bariatrics t
    r41_password_change review-agent-bariatrics f
    r42_migrations dictation 7
    r42_migration_last dictation 0007_choose_mode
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
    r42_workspace_id bariatrics-weight-loss 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde
    r42_workspace_id gastroenterology a2ce9b87-5a80-46fa-89f7-8eb30b18e527
    r42_workspace_id gastroenterology ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8
    r42_workspace_id neurosurgery c19e918c-e640-4a8d-b11a-c27723bc861d
    r42_workspace_id orthopedic-surgery 49680997-2a2e-450b-8140-5109105f95bc
    r42_workspace_id orthopedic-surgery 22d897fa-f6b7-4ebf-80ec-d33ba181b236
    r42_workspace_id vascular-surgery-vein a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d
    r42_access bariatrics-weight-loss on
    r42_access bariatrics-weight-loss none
    r42_access gastroenterology on
    r42_access gastroenterology none
    r42_access neurosurgery on
    r42_access ophthalmology-eyes none
    r42_access orthopedic-surgery on
    r42_access orthopedic-surgery none
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 36972
    r42_security_events dictation.access_set 5
    r42_app_role_super cptstudio t
    r42_indexes dictation 61
    r42_indexes_invalid dictation 0
    r43_jobs_date 1
    r43_runs_date 2
    r43_bulk_documents 1
    r43_bulk_states 0
    r43_bulk_events 4
    r43_bulk_rate 0
    r44_column dictation_dictation.choose_mode varchar(10)/not-null/'doctor'::character_varying
    r44_choose_mode_not_doctor 0
    r44_state choosing 0
    r44_job pick_type 0
    r44_job check_table 0
    r44_run pick_type 0
    r44_run check_table 0
    r44_event dictation.type_counting 0
    r44_event dictation.type_count_failed 0
    r44_event dictation.type_sending 0
    r44_event dictation.type_finished 0
    r44_event dictation.type_read_again 0
    r44_event dictation.type_picked 0
    r44_event dictation.type_asked 0
    r44_event dictation.type_waits 0
    r44_event dictation.type_chosen 0
    r44_event dictation.table_checked 0
    r44_event dictation.table_check_resent 0
    r44_event dictation.table_check_resend_refused 0
    r44_event dictation.table_check_requeued 0
    r44_event dictation.note_labels_counted 0
    r44_claimed decisions 0
    r44_claimed edits 0
    r44_template_dictations vein.duplex@3 0
    r45_column studio_codinground.page_facts jsonb/null/none
    r45_column_set studio_codinground.page_facts 24
    r45_drafts_checked 0
    r46_access 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde none
    r46_access 187a392d-29a7-4852-850d-16b61a2eba13 on
    r46_access 22d897fa-f6b7-4ebf-80ec-d33ba181b236 none
    r46_access 49680997-2a2e-450b-8140-5109105f95bc on
    r46_access a2ce9b87-5a80-46fa-89f7-8eb30b18e527 none
    r46_access a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d on
    r46_access ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 on
    r46_access c19e918c-e640-4a8d-b11a-c27723bc861d on
    r46_access ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 none
    r46_workspace 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde bariatrics-weight-loss
    r46_workspace 187a392d-29a7-4852-850d-16b61a2eba13 bariatrics-weight-loss
    r46_workspace 22d897fa-f6b7-4ebf-80ec-d33ba181b236 orthopedic-surgery
    r46_workspace 49680997-2a2e-450b-8140-5109105f95bc orthopedic-surgery
    r46_workspace a2ce9b87-5a80-46fa-89f7-8eb30b18e527 gastroenterology
    r46_workspace a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d vascular-surgery-vein
    r46_workspace ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 gastroenterology
    r46_workspace c19e918c-e640-4a8d-b11a-c27723bc861d neurosurgery
    r46_workspace ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 ophthalmology-eyes
    r46_password_others cb4ae1e07c8976799a873c67c399ac84695ecf1bf52cebfd29483a211b17fb6a
    r46_password_set owner-eyes usable
    r46_password_set review-agent-eyes usable
    r46_password_change owner-eyes t
    r46_password_change review-agent-eyes f
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r47.sh holds it before app
and post_check_r47.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:09dee0ef3f3b;
  converter replaces release 4.6's converter with the revision's image.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made); the containers web and worker replaced
  9151 -> 9150, each given CPT_STUDIO_QUOTE_CHECK=on beside release 4.6's six settings and nothing else new in either
  environment (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); the worker started with
  the same memory cap and swap (2560m) and every other limit of either container release 4.6's; quillmd-cpt's upstream to
  9150 (STAGE_9150); release 4.6's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r47.py's list, which pre_app_r47.sh,
baseline_diff_r47.sh and post_check_r47.sh all carry - are not compared by number; post_check_r47.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r47.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r47.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r47.py
before app and post_check_r47.sh after it take it as a count that may only fall (a rise DIFFERS). Release 4.7 declares no
row (it adds no migration and provisions nothing), so every other row of the reading is unchanged - the studio migrations
(32, 0032_codinground_page_facts last), release 4.2's dictation rows (content types 17, permissions 68, the indexes as
read), release 4.3's other five bulk rows, release 4.4's rows (its column as its app left it, its choose_mode count and
its 22 count rows), release 4.5's rows (its column studio_codinground.page_facts jsonb/null/none as its app left it, the
rounds holding a page check, the drafts in review with a finished line check), release 4.6's rows (every workspace's
Dictation switch row, workspace by workspace - r46_access; each workspace's category - r46_workspace; the eyes category's
two accounts' password rows and every other account's hashes - r46_password_*) - and the clinical counts - encounters,
documents, rounds, runs, answers, decisions, exports, dictations - identical, and the members and accounts as before (a
member's password changed in the window is a finding).

## After the install: the live check (ordinary use, not a phase)

After post_check_r47.sh ends `post-check exit 0`: `live_check_r47.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.6's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk;
the review dialog's hidden page paragraph; release 4.6's plain page words - CODED_BEFORE and the viewer's three sentences -
its upload name rule and the shell's accept list) and release 4.7's: /api/session with the revision's client header
(customer-2026-12-18) 200 and release 4.6's (customer-2026-12-16) 409 client_outdated - a page of release 4.6 left open is
told to reload; the shell naming the revision's hashed app.js and styles.css (each moved) with billing.js, bulk.js and
bulk.css, and the revision's hashed dictation.js (moved) and dictation.css read by their URLs - HEAD, signed out: no page
the agent may open names them (app.js 0179d4098342, styles.css f1352056d7d6, dictation.js af0f84bfcdc1, dictation.css 44daf502d3e1, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - release_r47.json static_hashes at the revision: app.js, styles.css and dictation.js moved (release 4.6's e9b28f1a6a09, f35d4c411dd3 and c89dd34a1e0a), the other three release 4.6's) - each 200 and immutable; the served app.js carrying the quote check's
words - READ_PREFIX ("Second reading of the page image: ") and READ_WORDS' five answers - each cut from the revision's
own app.js, never retyped. The live check opens no document and sends nothing new as the GI agent: no route was added, and
the GI agent sends no POST but its own sign-in and sign-out (release 4.3's design). No live walk is planned: the quote
check reads only pages with no text layer, so no document a check could upload proves it without a paid coding round;
its paid end-to-end runs are release 4.7's three paid tests on their test copies (PAID_CHECKS_RESULT), never a real
doctor's visit (AGENTS.md: production verification); no account the lead can sign in with on live may dictate (release
4.4's act report; D689). The post-check log it takes is the newest post-check-r47-<stamp>.log in act/ (release 4.6's
review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r47-act-20261220/release/live_check_r47.py --tree
<act>/cpt-studio --revision 09dee0ef3f3bc7c493a6c6b0cc87cbc65c66acf5 --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r47.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 4.6 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations; release 4.2's dictation tables, their rows and every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's and release 4.6's rows; the stored reports (no export made, no stored PDF made
again at install); the speech key's copy and the coder's copy (unread, unrotated: the coder's rotated by its own act of
2026-12-17); every variable of the web's and the worker's environment but the one added, CPT_STUDIO_QUOTE_CHECK=on; every
limit of the web and the worker; nginx's quillmd vhost and every co-tenant; the database container; /etc/cpt-studio/;
release 4.6's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; PRE-APP PASS before app (no migration
pending, release 4.6's pair on 9151 with 8 documents at once and its worker the declared 2560m cap, release 4.6's rows as
its use left them); verify ok; post-check exit 0 (no row moved but the set-aside ones, the seven feature settings in the
receipt and both containers and neither check's effort, the coding figures 8 and 25 in the receipt and both containers,
the worker's memory cap and swap the declared ones, every workspace's switch row as before, release 4.6's rows as before,
release 4.6's pair replaced 9151 -> 9150); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.6's pair serves throughout; the new converter speaks the converter's protocol -
  release 4.6's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r47.sh switch-back` to release 4.6's pair (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r47.sh
  and a recorded decision; quillmd-cpt back to STAGE_9151. Nothing of the database is undone - there is no migration.
  Its limits, told to the owner before the commit:
  1. release 4.6's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent;
     it codes 8 documents at once and runs its worker under 2560m, as before; it is given CPT_STUDIO_QUOTE_CHECK, which
     release 4.6's settings never read;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); release 4.6 runs the date stage, so a batch waiting for its date never refuses it;
  3. release 4.7's data, which release 4.6 reads otherwise - no code changed in any case - listed by id by
     switchback_read_r47.sh: release 4.6's encounter page does not show a quote check run at all - it chooses its run
     cards and its document total by purpose lists that hold no quote_check (operator.py round_runs and revision_spend:
     jobs.PURPOSES; date_runs: bulk.DATE_PURPOSES; specialty_runs: fable_specialty.PURPOSES), so the run has no card, no
     cost and no reconcile control there; only a standing hold an account refusal of one set is listed, by its stored
     purpose, on the console's first page - and release 4.6's Spending page and billing console leave quote-check runs
     out of every figure and call them earlier requests (R47SW-1, D1159: the operator's money reading alone; it reverses
     on a forward install); a line the quote check held stays "Needs your review" as stored, its second reading no longer
     drawn; a round first built with the ICD-10-CM Index (its reader answered, its checker request built with the Index
     lines) and stopped before its record was written - the switch-back's close stops every round release 4.7's pair had
     queued or was coding - goes on under release 4.6 only by a person's Resume, which reuses every read the round
     already paid for (release 4.6's jobs._reused: a succeeded run of the purpose, its request never compared): its
     reader's answer, made with release 4.7's section words, is kept, and so is its checker's if it had answered, made
     with the Index lines; only a checker that never answered is asked again, by release 4.6, without the Index lines or
     the section words (D1149); a verified document quote is filtered again on release 4.6's surfaces (display only);
  4. a page of release 4.7 left open meets release 4.6's 409 and reloads into release 4.6's page (the client build moves
     back).
- An app that did not end exit 0: rollback-app by hand through the door, the database judged row by row first.

## Known limits

- The quote check, the section words, the document quotes and the Index have no switch the practice sees: every practice
  has them once release 4.7 serves; the quote check's is the installer's own constant, on.
- The quote check fails closed only toward a person, and its reading words are a second reading of the page image, never
  a match with the file; R47L-CLIN-A (D1159): the whole-line guard of R47B-CLIN-1 hides a not-on-the-page finding when
  another quote of the line was rewritten by the filter - the line stays held, so the doctor sees "Needs your review"
  without that reason (per-quote wording needs a contract change: D1147 (a)); R47L-CLIN-B: the held note still says it
  waits for review after a decision (cosmetic, release 3.2's precedent).
- With the quote check on, a code job's worst case at 8 documents at once - the converter's queue wait in place of
  CONVERT_SECONDS - is 8,655 s, past CODE_STALE_SECONDS_QUOTE_CHECK (8,400 s): release 4.6's known-limit class
  (R46D-MEM-1, D1104; D1147 (b)), no practical effect - a sweep never takes a job a thread of the process runs.
- The identity claim is narrowed (D1159 R47ID-2): with QUOTE_CHECK off, every request and done write of the quote check's
  code is release 4.6's, but the operator's round card shows a "Quote check: none" row; with it on (as installed) the
  check sends as R47-1 to R47-5 say. Every ICD-10-on reader and checker request differs from release 4.6's by the section
  words' sentence and the checker's by the Index lines (requests_moved: release_r47.json coding_path).
- The document quotes (D1154, D1160): quotes on picture or drawn-text pages are never verified (the API can cite nothing
  there), so they stay filtered; R47DQ-CLIN-2: a verified quote keeps its line's "not matched to the file word for word"
  label; DQR-1 (two vendor names glued) and DQR-4 (an unmapped ligature in a PDF text layer) are recorded limits; DQR-2
  (a model-written modifier holding a vendor's name reaches the API, record.json and codes.csv unfiltered; the PDF filters
  it), DQR-3 (a model's diagnosis 'code' with no ICD-10 shape shown as written) and the bulk date card's unfiltered model
  words are pre-existing and are the model-written-words item's, after this release (D1161 (e)).
- The section words (D1153): CLIN-1 - a checker reply discussing another line inside a section under an allowed label now
  reads, its quote filed under the section's own line as citation evidence (status still from the verdicts).
- The Index (D1149): 978 unresolved and 25 ambiguous references shown as CMS's words only; about 96 MB a release in the
  worker; the descent (slice 3) is not in this release (D1158) and ships only with its own refutation and paid test.
- The switch-back's limits above, read in release 4.6's code (operator.py's run lists - round_runs, date_runs,
  specialty_runs, revision_spend - and holds_view; spend.SPENDING_PURPOSES; customer.py; jobs._reused and
  jobs._kept_tables: release 4.7's package review, DECL-SB-1 and DECL-SB-2) - never on the live host, and no release 4.7
  data switched back on the test copy unless the rehearsal of record says so (REHEARSAL_RESULT).
- The paid figures are the three paid-test copies' (made-up documents, scans, photos and eye notes); no real doctor's
  document was paid-checked.
- Release 4.6's own limits stand (its act report's Known limits); the eyes owner's first sign-in window (72 hours from
  release 4.6's provisioning, 2026-12-19 20:39:59Z) is release 4.6's, not this act's.

## What is not claimed

- That the quote check reads a real doctor's scan or photo well: its paid evidence is release 4.7's probe copy's made-up
  pages; the first real one is a member's.
- That no customer can ever read a vendor's name: the vendor-name filter's known limits above stand (DQR-1 to DQR-4).
- That the Index makes the checker right: it is given facts; its paid evidence is the ICD-10 probe copy's (PAID-CHECKS.md).
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, or the paid tests until PAID_CHECKS_RESULT
  says so.
- That the live check exercises the quote check or a verified quote: it reads their words in the served app.js alone.

## Stop conditions

Release 4.6's, in release 4.7's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act
under this declaration (After a PRE-APP STOP); an UNEXPECTED line or any exit but 0 in the post-check or the live check
keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the new web in its first hour but /health/ is STOP AND
JUDGE; an objection of the owner's to a told item stops the act before the next phase up to app (after app, the lead
decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge; a baseline reading
that baseline_r47.sh judges SWAP RESET (its exit 5) is restored under its own ruled act before any number of it is used.

## The window

STAY_OFF_FROM Sunday 20 December 2026, 14:00 UTC = Sunday 20 December 2026, 06:00 Pacific (PST) (the told message's own words: "from 14:00 UTC (06:00 Pacific) until I tell you the install has finished", on its "When" line's day, Sunday 20 December 2026; until the owner is told the install finished; item 8's reading no sooner); WINDOW Sunday 20 December 2026, 14:45–16:45 UTC = Sunday 20 December 2026, 06:45–08:45 Pacific (PST) (the told message's own words: "Sunday 20 December 2026, 14:45–16:45 UTC (06:45–08:45 Pacific)") (about 2 minutes, the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-19T19:15:19Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r47.sh's read-only reading, exit 0, its stderr empty, read_at 2026-12-20T13:10:25Z - 6 min 24 s BEFORE the told message (13:16:49Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r47-act-20261220/build/before-told/baseline-before-told-20261220T131024Z.txt, lines 322 and 323, sha256 acd9b3749a9f98aa, its swap limit held): the daily runs about 19:15Z, so the next falls after the window's end (16:45Z), and its rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the weekly ran Wednesday 2026-12-16 19:06Z and falls next on Wednesday 2026-12-23 - neither falls in the WINDOW (14:45 to 16:45Z); the owner told at 2026-12-20T13:16:49Z - one told message, one message and the last of its turn (its record's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r47.md item 5; D1182), in session 3cf021ff-a1ff-425a-a77b-ce8943c187b4's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/3cf021ff-a1ff-425a-a77b-ce8943c187b4.jsonl, line 6723, at 2026-12-20T13:16:49.008Z: 2145 characters (2149 bytes as UTF-8), sha256 ba4f8b30a7816b096100f2e73eea02924103088bca26f404f417e54c8abca3da; its text kept at /home/claude/cpt-lead-20261220/pending/told-r47/told-1.md (0600), byte for byte the sent text plus one final newline (2150 bytes, sha256 a30404a00962cd1001d8079a51190d4cb599a7fa4c17983e063022f5097f42a9) - what installs (the quote check on pictures, scans and drawn text, holding a line for review unless every quote is found, no code changed; the document quotes shown exactly as written, everything CPT Studio writes still filtered so no customer learns the AI vendor; the section words; the official ICD-10 Index lines for the second check, the fuller Index step waiting for its redesign); when (Sunday 20 December 2026, 14:45-16:45 UTC, 06:45-08:45 Pacific, about 2 minutes, the site online); the stay-off from 14:00 UTC (06:00 Pacific); one reload; the money (nothing at install, billing off; the check's one more request on picture-quoted rounds, the Index a few cents a round, the live check no AI request, about $13 of paid tests); synthetic-only and no live walk; the switch-back and its limits (Dictation Studio showing but sending nothing, the quote check's runs out of 4.6's Spending figures, a held line staying "Needs your review" without its second reading, an Index-given round going on only when a person resumes it, verified quotes filtered again, one reload); nothing needed from him - no key, login, money or deletion; no changing phase up to app starts after the
window's end.
