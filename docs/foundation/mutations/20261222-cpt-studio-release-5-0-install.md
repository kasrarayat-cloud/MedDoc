# Prospective declaration: CPT Studio release 5.0 (0ed1c68c16aa to b3d1b21b71e4), the specialty check, anesthesia rounds and the rounds made after an answer move from claude-fable-5-2 to claude-opus-5-6 - blue/green over release 4.9 with the site kept online: no migration, no reference data, no new package, no static file, no provisioning, no nginx change, billing off, Dictation as release 4.9 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261222-cpt-studio-release-5-0-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name
in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r50.sh refuses the
committed declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act
checkout in parentheses, the package as run, the feature, coding-model, coding-figure, worker-memory, billing and
payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 5.0 runs no
access act), the stages, the Baseline block, the database container's line below it and the deltas table (NO row:
release 5.0 declares no database delta) - are read by act_r50.sh, pre_app_r50.sh, baseline_diff_r50.sh,
post_check_r50.sh and live_check_r50.py in exactly these forms. Written from release 4.9's committed declaration
(docs/foundation/mutations/20261222-cpt-studio-release-4-9-install.md); the draft's own consistency is held by
tests/t_decl_r50.py and tests/t_docs_r50.py. The package was derived at M0 (REPOINT-r50.md names it); repoint_r50.py
moves it to the release PR's merge commit on main, from which the revision's placeholders are filled
(PLACEHOLDERS.md). -->

Authority: the owner's orders of 2026-12-21, in their own words - "ok then run test for Opus 5.6 and report me asap we have
around $49.80 left i need to know if Opus5.6 works better since it has higher accuracy tho" and "if opus 5.6 doing less
lrice with higher accuracy then run it tell me what is the new workflow i dont wanna waste time"; the ruling recorded with
release 4.9's code (docs/foundation/rulings/2026-12-21-cpt-studio-opus-5-6.md: R49-2, only what was tested moves, each other
send "until its own paid test"; R49-3 nothing else changes; R49-4 a round's reader and checker are one model's; R49-5 each
run priced and recorded as the model it was sent to) and what release 5.0's code adds to it (R50-1, these three sends move;
R50-2, what stays; R50-3, a switch-back takes the models back too); the lead's D1268 to D1277 (the paid checks, each with
its rule written before its first send, and what each showed); D1267 (release 4.9 installed and live) and D458 (no
questions: decide, do, record; money, keys and deletion of data stay the owner's). Standing authority (AGENTS.md: build,
prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.9's installed revision to the revision)

`0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643..b3d1b21b71e4e55db1c7a614e09a14a6e685d77e`: 21 files changed, 1647 insertions(+), 205 deletions(-) - 15 under cpt-studio/ (15 files changed, 507 insertions(+), 198 deletions(-)), 4 under docs/, scripts/ci/verify-cpt-studio.sh (the gate GitHub runs, which nothing installs) and rebuild/ops/test_submission_recovery.cjs, a test of another product (git diff --shortstat, read at this fill); first-parent merges #1598 (b3d1b21b7, the gate's own list of tests corrected, scripts/ci/verify-cpt-studio.sh alone: 1 file changed, 7 insertions(+), 5 deletions(-)), #1597 (5f19c5402, fix/cpt-opus56-followup-20261222, release 5.0's own: 18 files changed, 541 insertions(+), 200 deletions(-)), #1596 (3b9abe596, release 4.9's act report: 1 file changed, 167 insertions(+)) and #1595 (c3d50d5fc, release 4.9's declaration: 1 file changed, 932 insertions(+)) - #1595 and #1596 docs alone; release_r50.json re-derived at the revision by repoint_r50.py - written from DELTAS-r50.md and `git diff --shortstat 0ed1c68c16aa... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.9 named (DIFF_MERGES: the docs merges - release 4.9's declaration,
#1595, and its act report, #1596 - outside cpt-studio/, the door and the co-tenant check, so nothing of them is built or
installed by this act -, and release 5.0's own release PR, fix/cpt-opus56-followup-20261222: ONE declaration for its one
change).

What moves: the model named in the requests of the specialty check before a document's first coding, of an anesthesia
round's two readings and its check of quotes, and of the two readings of a round made after the practice answered a question
or corrected the date of service. Each names claude-opus-5-6 in place of claude-fable-5-2 and is otherwise release 4.9's:
the same instructions, effort, document, output limit and fallback setting, no cache (cpt-studio/tests/test_coding_models.py
puts the model's name back in each and finds the request release 4.9 sends). With them, three things of the code act (a fourth,
how a stored request marked for the prompt cache is read, acts only once that cache is on: DELTAS-r50.md section 7). A finished
read of the specialty check is now reused whichever model made it, as a quote check already was, and neither is hidden by a
later free failure of the same request (studio/jobs.py kept_check), so the install buys none twice. A switch-back gives the
earlier pair that pair's own coding models, read from its own installer in git, never this revision's (D1273). And one
sentence of the admin site's Spending page says that a run is priced as the model that ran it. The files are named in
DELTAS-r50.md section 7.

What does not move: every other request, byte for byte release 4.9's - the reader's, the checker's and the quote check's of
a document's own round, on claude-opus-5-6 since release 4.9, and the bulk upload's date reads, the document search and
Dictation's note writer, on claude-fable-5-2; the deploy diff none (deploy/ and the Dockerfile unchanged since release 4.9);
NO migration (studio stays at 0032_codinground_page_facts, dictation at 0007_choose_mode: release_r50.json
migrations.pending []); requirements.txt, requirements.in and requirements-dev.* unchanged; the installer's seven feature
settings, its documents at once (8) and its worker's memory cap (2560m) release 4.9's; the client build
(`customer-2026-12-19`, so no open page is told to reload) and every static file; no route, job kind, run purpose, audit
kind, state or hold reason added; the worker's stage kinds (`code, date`). As in release 4.9, the settings can also name an
effort of its own for the reader and for the checker, and a prompt cache; the installer gives none of them.

Revision to install: `b3d1b21b71e4e55db1c7a614e09a14a6e685d77e`, the merge commit on main of release 5.0's branch (fix/cpt-opus56-followup-20261222,
at the final head 7f2009ae9a7b202aee59563474c42a0b1b4598b4, its tree the final head's on the install paths: REPOINT-r50.md). Release 4.9's installed
revision, the pair this act replaces: `0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643` (installed 2026-12-22, D1267: image
cpt-studio:0ed1c68c16aa = sha256:3f560317cfb30341df23a81bea560b4e7108fd3cbdc2454aa630db7e63034e10, its web on
127.0.0.1:9150 behind STAGE_9150 since its own app's blue/green switch, 9151 -> 9150 at 05:02:03Z; read before app by
pre_app_r50.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r50-act-20261222), every phase through /home/claude/cpt-r50-act-20261222/release/act_r50.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261222-cpt-studio-release-5-0-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision b3d1b21b71e4e55db1c7a614e09a14a6e685d77e --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r50.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r50.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r50.sh its
own four, a difference a bound stop): act_r50.sh 44546c6489220cee, pre_app_r50.sh 5e0d6b6750a71579, post_check_r50.sh
f6f909ba6795048f, baseline_r50.sh daba6d34d660b7b3, baseline_compare_r50.py 92220b147641aea5,
baseline_diff_r50.sh f3569a9a12f739f4, live_check_r50.py bf4a0ef3fd3abee2, access_report_r50.sh faae18158a1ed53b,
and the reads made around the act, held_check_r50.sh 750de22e6c98d920, main_diff_r50.sh 0970dfb4010cc97a and
switchback_read_r50.sh c78c296e31f8b94f; release 4.9's baseline_r49.sh d386149db1b9917c, unchanged, run by
baseline_r50.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r50.sh and post_check_r50.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r50.md
item 6): it stands in no binding paragraph of release 5.0 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on CPT_STUDIO_QUOTE_CHECK=on`.
(The revision's installer's seven literals - release 4.9's, unchanged: release_r50.json seven_settings; AUTO_ANSWER off,
so no D-F-45 line; neither check's effort given, each the coder's: a container or an installer that names
CPT_STUDIO_SPECIALTY_CHECK_EFFORT or CPT_STUDIO_QUOTE_CHECK_EFFORT is refused, as in release 4.9.)

Coding models before: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-fable-5-2 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-fable-5-2 CPT_STUDIO_MODEL_ANSWERED=claude-fable-5-2`.
Coding models at install: `CPT_STUDIO_CODER_MODEL=claude-fable-5-2 CPT_STUDIO_MODEL_READER=claude-opus-5-6 CPT_STUDIO_MODEL_CHECKER=claude-opus-5-6 CPT_STUDIO_MODEL_QUOTE_CHECK=claude-opus-5-6 CPT_STUDIO_MODEL_SPECIALTY=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWER=claude-fable-5-2 CPT_STUDIO_MODEL_DATE=claude-fable-5-2 CPT_STUDIO_MODEL_ANESTHESIA=claude-opus-5-6 CPT_STUDIO_MODEL_ANSWERED=claude-opus-5-6`.
(THE CHANGE is the difference between the two lines: SPECIALTY, ANESTHESIA and ANSWERED. The line at install is the model of
each coding send as the revision's installer writes it (install.py CODING_MODELS) into the web, the worker and every
one-shot but the image phase's own checks of the image. The line before is release 4.9's own nine: what release 4.9's
post-check read in its web and its worker (2026-12-22, 05:12Z), and what a switch-back gives them again, read from release
4.9's own installer in git. Both releases' settings read all nine names, so each line is what its pair asks for. SPECIALTY
is the specialty check's reads, three at most. By name: CODER_MODEL is what a send with no name of its own would take;
ANSWER is the document search, which is off (AUTO_ANSWER); DATE is the bulk upload's date reads; ANESTHESIA is an anesthesia
round's reader, checker and quote check; ANSWERED is the reader and the checker of a round made after the practice answered
a question or corrected the date of service, whose quote check goes where the document's own does. What each move rests on
is PAID_CHECKS_RESULT's to say. Held: decl_precheck_r50.sh both lines to release_r50.json before the commit; act_r50.sh the
revision's own nine to the line at install at every phase, so a difference stops the act at its first preflight;
post_check_r50.sh app's receipt's coding_models and the web's and the worker's environment to the line at install after app
- a name missing, a name more or another model is an UNEXPECTED line.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(Release 4.9's, unmoved: 8 documents at once, the installer's own INSTALLED_FIGURES, and the settings' 25 US dollars a
document; the revision's installer gives every container it starts the same, a switch-back's earlier pair too. Read from
release_r50.json coding_figures and held: pre_app_r50.sh to the running web's and worker's environment before app,
post_check_r50.sh to app's receipt's coding.figures and both containers after it.)

Worker memory before: `memory=2684354560 memory_swap=2684354560`.
Worker memory at install: `memory=2684354560 memory_swap=2684354560`.
(Release 4.9's, unmoved: 2560m with its swap equal (the lead's D1097), and the revision's installer keeps WORKER_LIMITS
('2560m', 256, '1g') - derive_release_r50.py refuses any move of it, at M0 and at the repoint's --final. Held:
pre_app_r50.sh the running worker to the line before app, post_check_r50.sh the worker app starts to the line at install,
decl_precheck_r50.sh both lines to release_r50.json.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 4.9, unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 5.0 runs no access act;
act_r50.sh and post_check_r50.sh refuse such a line. The workspaces with no Dictation switch row - every workspace whose
r46_access row reads none in the Baseline: five after release 4.9's act, a bariatrics-weight-loss, an orthopedic-surgery, a
gastroenterology, the eyes practice's and the anesthesia practice's - stay off: the owner's to ask for, unchanged here.)

The stages: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.9's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 4.9; quillmd-cpt holds STAGE_9150 before app, written by release 4.9's own app at its S3, 2026-12-22 05:02:03Z,
D1267; app's S3 writes STAGE_9151).

## The phases, in order (act_r50.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.9's on 9150).
2. `image` - the revision's image `cpt-studio:b3d1b21b71e4`, built as the installer builds it, on baseline_diff_r50.sh's
   BASELINE PASS at most 900 s old. Its requirements are release 4.9's, so its requirements (pip) layer is a cache hit
   only if release 4.9's act-built layer survived (COPY's key is the file's bytes and mode), else it is built again from
   the same pins - pip install against PyPI, WITH the network. About 16 s for that layer: the
   rehearsal's r1 build, its PIP_LAYER_SECONDS line ('built' or 'cached', said which).
3. `converter` - the revision's converter (sealed, no network), replacing release 4.9's. After it, and before the next
   preflight, the lead's free token count of claude-opus-5-6 with the installed key (MODEL_ACCESS_RESULT's condition; no
   phase, nothing generated, nothing written).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r50.sh, not a phase - PRE-APP PASS: NO migration pending; the serving pair release 4.9's, its coding figures and
   its worker's memory cap the lines before; no job queued or running and no send in flight) then `app` -
   `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live
   --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies
   nothing), the blue/green switch 9150 -> 9151, the new pair given the nine coding models of the line above beside release
   4.9's seven feature settings, 8 documents at once and its worker the 2560m cap, the stored states recomputed (none
   expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

- Nothing new to look at, in CPT Studio or in Dictation Studio: no word, button or notice of a member's page moved, and an
  open page goes on working (the client build stays customer-2026-12-19).
- After the switch, Claude Opus 5.6 does three steps Claude Fable 5.2 did: it checks that a document is the practice's own
  specialty, it codes anesthesia records, and it makes the two readings of a round that follows an answer or a corrected date
  of service - with the same instructions and the same effort. An answer can differ from the one Fable 5.2 would have given,
  as two readings by one model can; what the paid tests showed is PAID_CHECKS_RESULT's.
- CPT Studio's own pages, reports and exports name no model, as in release 4.9 (the owner's D1148), with release 4.9's one gap
  (Known limits: the word "Opus" alone).
- The operator's console shows the move: an encounter page's "Model requested / returned" row reads claude-opus-5-6 for a
  moved send, and its total and the Spending page read each run at its own model's rates (the Billing page's 30-day average
  would too: billing is off, and its pages answer 404).
  The Spending page's first paragraph now says so. Every document coded before the switch keeps its codes, its cost and the
  name of the model that made each run.

## Cost and time

- At install: no paid send by the act. After the post-check, the live check sends nothing new (GET and HEAD, the GI
  agent's own sign-in and sign-out).
- After install, on the owner's funded Anthropic account, billing off: a moved send is priced at half of Claude Fable 5.2's
  rates, $4 a million input tokens and $20 a million output against $8 and $40 (cpt-studio/studio/fable/pricing.py, release
  4.9's file unchanged). How many tokens each model spends, and so what a document costs, is measured by the paid tests alone
  (PAID_CHECKS_RESULT). A send that did not move costs what it did.
- A document's ceiling stays 25 US dollars. What a send reserves against it before it is sent moves with its model: at
  20,000 counted input tokens and the two attempts a send may make, $4.998 for a Claude Opus 5.6 request and $9.996 for a
  Claude Fable 5.2 one (release 4.9's figures, its pricing.py unchanged). So a moved send reserves half of what it reserved in
  release 4.9, and no send reserves more. A reserve is never a charge.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time, its pip layer built or cached as it says (PIP_LAYER_SECONDS), plus the converter,
  the pre-app reads, app and verify; never the rehearsal's warm rebuild).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1736 of 1736 passed; summary sha256 c44638c050ad7b8a` - the whole runner at the revision: tests/run_tests.sh b3d1b21b71e4e55db1c7a614e09a14a6e685d77e /opt/meddoc-pro/.worktrees/cpt-opus56-followup-20261222, after the repoint's --apply (REPOINT-RECORD-20261222T090521Z.md) and derive/sha_list_r50.py; and the whole mutation batch at the revision, tests/run_mutants.sh in 8 parts at once (--only, every id in exactly one part, the test database's part after run_tests.sh had ended): 195 of 195 breakages caught by their own check, each restored sha256-equal, their 31 unbroken controls passed, every file of the package unchanged by each part (lead/proof/prove.py, sha256 f775138ed63d98a6; /home/claude/cpt-r50-act-20261222/lead/proof/b3d1b21b71e4/result.json, sha256 2b675a7972992127; /home/claude/cpt-r50-act-20261222/lead/proof/b3d1b21b71e4/console.log, sha256 d282a72d2137d3da). For b3d1b21b71e4
- CANDIDATE_TREE: main_diff_r50.sh with the revision b3d1b21b71e4 against itself: the line after `diff rc` 0 (console /home/claude/cpt-r50-act-20261222/release/act/main-diff-r50-20261222T090538Z.console, sha256 1222c97b916d1867) - an identity by design: the candidate (act_r50.sh's, release_r50.json's and derive_r50.py's) is since repoint_r50.py's move (REPOINT-RECORD-20261222T090521Z.md) the revision itself, whose tree a20326221bb11334808d1b7e7d01eed18ecddc3e is the pull request's final head's, 7f2009ae9a7b202aee59563474c42a0b1b4598b4; a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r50.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the whole suite as CI runs it, on the revision itself: main's own cpt-studio run 51017301568 checked out b3d1b21b71e4e55db1c7a614e09a14a6e685d77e (tree a20326221bb11334808d1b7e7d01eed18ecddc3e), success: the Django suite - Ran 6519, OK (skipped=30); identity - Ran 30, OK; the release 3 list - Ran 438, OK; the release 4 list - Ran 40, OK; the installer and operator modules - Ran 1536, OK (skipped=30); verification - Ran 58, OK; ops/test_walk.cjs 124 passed of 138, 14 skipped; pip-audit: no known vulnerabilities but the one set aside by name, CVE-2026-137940 in Pillow's ImageMath, which nothing imports and no release fixes yet (D1266; /home/claude/cpt-r50-act-20261222/lead/ci/cpt-studio-b3d1b21b71e4e55db1c7a614e09a14a6e685d77e.log, sha256 a2aac33613170110). CI skips every browser test (BROWSER_GATE)
- BROWSER_GATE: carried, not run: release 4.9's own result (/home/claude/cpt-r49-act-20261221/lead/fill/values/BROWSER_GATE.txt, sha256 9f578fb29fb203d9) - the twelve Chromium modules with Playwright, 44 of 44 parts exit 0, 113 tests, all OK, and ops/test_walk.cjs with Playwright, 179 of 180 and the one that asks git for its checkout 1 of 1 in a worktree - because no file of the pages moved: git diff --name-only 0ed1c68c16aa b3d1b21b71e4 is empty over the static files, dictation/, client_contract.py, both address tables, the walk's own files, tests/support and the twelve modules themselves (read at this fill). The one template that moved, studio/templates/studio/ops_spending.html, is an admin page: the Django modules that ask for ops/spending are test_admin_console, test_admin_host, test_console_fonts, test_count_refusal, test_operator_console, test_r4_console, test_r4_scaffold, test_read_audit, test_specialty_console, part of main's own cpt-studio run on the revision (SUITE_RESULT). The code behind the pages did move (studio/features.py, studio/jobs.py, studio/management/commands/provision.py, studio/quotecheck.py, studio/specialty.py): what shows it is that same run, not the browser's. As CI runs it, without Playwright: 124 passed of 138, 14 skipped (/home/claude/cpt-r50-act-20261222/lead/ci/cpt-studio-b3d1b21b71e4e55db1c7a614e09a14a6e685d77e.log, sha256 a2aac33613170110) (no static file, script or client contract moves, and one sentence of one admin template
  does; a browser result of release 4.9 may be carried by file identity for what did not move; it is then said to be
  carried, never said to have run)
- CI_CITATION: read 2026-12-22T10:27:10Z by full SHA (b3d1b21b71e4e55db1c7a614e09a14a6e685d77e; each run's own head_sha checked) and by branch main (gh run list --branch main), both views the same runs - the lead's read (/home/claude/cpt-r50-act-20261222/lead/ci/main-reading-20261222T102708Z.txt, sha256 99448e864e91d6d7): CI (push) run 51017301407 (2026-12-22T09:02:39Z to 2026-12-22T09:31:21Z, attempt 1); secrets-scan (push) run 51017301599 (2026-12-22T09:02:39Z to 2026-12-22T09:03:21Z, attempt 1) - each completed/success on that SHA; cpt-studio (push) run 51017301568 (2026-12-22T09:02:39Z to 2026-12-22T10:25:31Z, attempt 1) completed/success on that SHA. The pull request #1598's runs at its final head 7f2009ae9a7b202aee59563474c42a0b1b4598b4, read 2026-12-22T10:27:31Z by full SHA and by branch (/home/claude/cpt-r50-act-20261222/lead/ci/pr-reading-20261222T102729Z.txt, sha256 21fa6d78cb3b3f18): CI (pull_request) run 51011788120 (2026-12-22T08:33:17Z to 2026-12-22T09:01:54Z, attempt 1); secrets-scan (pull_request) run 51011788061 (2026-12-22T08:33:17Z to 2026-12-22T08:33:55Z, attempt 1) - each completed/success before the merge of 2026-12-22T09:02:35Z, the required checks. Its cpt-studio run 51011788233 (2026-12-22T08:33:17Z to 2026-12-22T10:12:37Z), on GitHub's test merge 74556a71b702, the merge commit's very tree a20326221bb1, ended in FAILURE after the merge, at its step "Checks, migrations, tests and dependency audit": one test of its 6,519 failed, test_every_sequence_keeps_the_invariants of tests.test_billing_property. It plays 40 made-up billing histories from fixed seeds, checks every money rule after each step, and asks at the end that each kind of event came up at least once: one payment paying two bills had not come up. No money rule was broken. The cause is the test's own: where a history refunds a charge, it picks one at random from a list the database returns in no stated order, so the same seeds play another history once the database reuses freed space in that table. Shown on this server, at the revision and at release 4.9's commit: ten quiet runs reached the same counts, that event once; with the table vacuumed at random moments the counts moved in six of seven runs, at both commits; a run in ten parts at the revision reached 38 of the failed run's 40 counts, the other two off by one, that event 0 times; with the list put in a set order, three of three vacuumed runs reached the same counts. No billing file moved since release 4.9, and the test gets its set order with the next release (DECISIONS D1287, D1288). The run that counts is main's own on the merge commit, above. Release 5.0's own pull request, #1597 (final head da10186a03ac), had merged on the required checks (CI run 50996463337 and secrets-scan run 50996463158, success); its cpt-studio run 50996463067 then ended in FAILURE (2026-12-22T08:31:25Z, at its step "Checks, migrations, tests and dependency audit"): five of the names its own list of pinned tests gives one by one (scripts/ci/verify-cpt-studio.sh) were the old names of tests #1597 had renamed with the sends it moved ("module 'tests.test_coding_models' has no attribute 'HeldBackRequestsTests'" and two like it), after its 6,519 Django tests (30 skipped) and its 30 request-identity tests had passed; nothing of the application, the installer or a test was at fault. #1598 gives the list the present names, and the runs cited above are the ones that count (DECISIONS D1282)
- REHEARSAL_RESULT: PASS - `rehearsal_r50.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r50-act-20261222/rehearsal-1; the lead's run; r1 built as cpt-r50-test:b3d1b21b71e4 from b3d1b21b71e4e55db1c7a614e09a14a6e685d77e, r0 as cpt-r50-test:0ed1c68c16aa from release 4.9) after its selftest (09:05:45Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called): from 09:05:45Z, its verdict at 09:11:28Z: REHEARSAL PASS - every GATE line of both logs a PASS, 70 GATE PASS in the harness log and 1 in rehearsal.log, no GATE FAIL line in either; its steps live0 13, forward 22, bulk 8, back 15, again 12 gates passed, 0 failed; the load lines m 17, s 100, b 121 and f 214, every sample 200; both containers gave the nine coding models after each switch, and the switch-back to release 4.9 served with its own nine (D1273); PIP_LAYER_SECONDS b3d1b21b71e4: 16 cached; IMAGE_BUILD_TIME b3d1b21b71e4: docker build 5.0 s; ACT_MINUTES 2 (72 s, measured on the test copy: image 5.0 s - r1's build -, PIP_LAYER_SECONDS 16 s added (r1's pip layer: 16 cached); the teardown at 09:11:30Z (the images cpt-r50-test:* kept, item 8's DRY_IMAGE among them); RESULT.md (written from the two logs, every figure asserted), logs/rehearsal.log sha256 499e74df4dd863fe and harness/logs/rh.log sha256 a84d837eb1f675da
- PAID_CHECKS_RESULT: The specialty check (D1268, D1269): PASSED. On 2026-12-22 at 05:22Z (run SC-20261222T052224Z of the test bench, on a copy of its own at commit 8df18f0a7d34, never live), ten made-up documents of another specialty (w01 to w10, four of them scans) were uploaded to practices they do not belong to, with the check on claude-opus-5-6 at high effort, the release's own. All ten were stopped and no code was released on any of them. The other half was shown on 2026-12-21: the same check on claude-opus-5-6 let through all 21 made-up documents of the practice's own specialty (runs X2 and X6), and each was then coded right. The money: $0.843785 by the bench's prices, about $0.68 at claude-opus-5-6's own. The carry: the whole requests of the check's three reads, for a practice of each of the six specialties the bench had, are byte for byte the same at the bench's commit and at 577b88392 (36 of 36, built offline from each commit's own code around two made-up documents), and the code that makes a document ready for them did not move. A practice of anesthesia is told of one specialty and one sentence more: that is the anesthesia check's to show, not this one's. One run of each document is one sample. Anesthesia rounds, and the specialty check inside an anesthesia practice (D1270; results D1272 and D1273): PASSED. On 2026-12-22, on a test copy running 577b88392 with the nine models its installer gives, never live, six made-up records, their keys frozen on 2026-12-20, were uploaded to an anesthesia practice in three pairs, each pair read by hand before the next. All 37 sends were asked of claude-opus-5-6 and answered by it, none by a fallback. Four anesthesia records (c13h, c14t, c9h, c19t) ran two rounds each: every first round asked for the facts that were missing and released no line with a guessed pricing modifier, and every round after the office's answer released its key's lines exactly, with their modifiers, minutes and provider. Two records of another specialty (c17h, a nurse's sedation record; c18t, a surgeon's report) were both stopped by the specialty check, c17h as unsure after its third read, and after a person's Code it neither was given an anesthesia line, code or minute. Two of the six pass by the lead's reading where the test's own tool prints FAIL, each by a rule older than the send: c19t also released 99100, which D1173 (2a) accepts listed or absent, and c18t asked no question but named the missing anesthesia record among its documentation problems, which D1174 (2) accepts. Claude Fable 5.2 had the same two readings. The money, by the app's own prices: $5.001608 (the pairs $2.252388, $1.943200 and $0.806020); Claude Fable 5.2 had cost about $12 for the same six. The carry: the runs were made on release 5.0's own code, one commit before the candidate its package was derived at; that commit moves the installer's switch-back and words of comments, no request, and each path that moved after it is named in the repoint's record. Not tried: a record complete enough for its anesthesia code to be released in its first round (each of the four asked a question first), and a very poor scan. One run of each record is one sample. Rounds made after an answer, outside anesthesia (D1271; result D1273): PASSED, three of three exact. On 2026-12-22, on the same test copy at 577b88392, never live, three made-up operation reports, each written with one gap on purpose, were uploaded to practices of their own specialties: an ankle fracture repair that never states the side (or-05), a laparoscopic gastric bypass with no length for the Roux limb (ba-09) and a balloon kyphoplasty that never names the levels treated (ns-03). Each first round asked for its one missing fact, the office's answer was typed as it had been frozen, and each round after it released one of its key's sets of codes exactly, with every diagnosis the key requires and none it does not accept (27814-LT; 43644; 22513 and 22515). All 18 sends were asked of claude-opus-5-6 and answered by it; each answer was stored as typed and each second round is recorded as made by the answers. The money, by the app's own prices: $2.067520. The carry: as for the anesthesia rounds. Not tried: a round after a corrected date of service, which takes the same setting and the same texts but for the date; an answered round of a scanned record; a second answer; an answered round of a gastroenterology, vein or eyes practice. One run of each report is one sample. The family check (D1275; result D1277): PASSED, four of four exact, so answered rounds move. On 2026-12-22, on the test copy at 577b88392, never live, two made-up notes that leave out what decides the family of their codes were each uploaded twice and answered once each way: a lumbar decompression at two levels with no word of the technique (ns-31) and the repair of a chronic rotator cuff tear with no word of the approach (or-31). Each of the four first rounds asked the right question, held the codes of both families for the answer and released none of either. Each round after the answer, read by hand line by line, released the lines of the family its answer gives and none of the family it rules out: 63047 and 63048 for the answer that names lamina, medial facet and foramen and no disc entered, 63030-LT and 63035-RT for the one that names a laminotomy and the fragment removed, 29827-RT for the arthroscopic repair, 23412-RT for the open one, each with the diagnoses of its key, the first one first. All 24 sends were asked of claude-opus-5-6 and answered by it, none by a fallback. The money, as D1277 records it: $2.692588. The carry: as for the anesthesia rounds. Not tried: claude-fable-5-2 on the same four cases, so this says that claude-opus-5-6 follows such an answer, not that it does so better or worse; a scanned record; a second answer. One run of each case is one sample. An earlier start of the same check was stopped by the test copy's own gate before anything was sent (D1276). (each test's rule was written before its first send, and how the evidence
  carries to the revision is said there: PAID-CHECKS.md)
- MODEL_ACCESS_RESULT: read with the INSTALLED key itself, inside release 4.9's act: the app's own free token count naming claude-opus-5-6, in a throwaway container of release 4.9's image, answered COUNTED at 2026-12-22T05:01:16Z (/home/claude/cpt-r49-act-20261221/release/act/model-access-20261222T050112Z.txt, sha256 e10b27844d3d3d7a). No key was copied or rotated since: no receipt of a secrets phase is later than that reading (the names of the install receipts, read at this fill), and this act runs none. What that does not say is that the account still may at the hour of this act: so the same free count is made again inside the act, after image and converter and before app, in a container of the revision's image (no document, nothing generated, nothing billed); an unanswered count is made again; refused, or never answered, app does not run. The owner was told of it (OWNER_TOLD). For the revision b3d1b21b71e4 (what is known at the commit of the live key's account and claude-opus-5-6.
  **The act has its own condition beside it, before app: one free token count naming claude-opus-5-6, made with the
  installed key and answered**, as release 4.9's act made it (RUNBOOK-r50.md item 11.3); refused or not made, app does not
  run)
- HELD_CHECK_RESULT: held_check_r50.sh 0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643 b3d1b21b71e4e55db1c7a614e09a14a6e685d77e, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-opus56-followup-20261222, as lead/after_merge.sh reads gives it; held_check_r50.sh 750de22e6c98d920; its output /home/claude/cpt-r50-act-20261222/release/act/held-check-b3d1b21b71e4-20261222T090533Z.txt, sha256 fa1fcd4fa43b90de, 52 lines, its stderr empty), its last line `possibly held: 4`: first-parent merges #1598 #1597 #1596 #1595; 9 runtime files (7 under cpt-studio/, the others: rebuild/ops/test_submission_recovery.cjs, scripts/ci/verify-cpt-studio.sh: the same count as git diff --no-renames --name-only with the script's own filter at this fill); the positive control deploy-prod.sh named by 79 files; 47 declarations and reports naming a runtime file of the range - 2 report(s) (not held by kind) and 41 declarations, each with every named revision an ancestor of the running revision, and 4 READ IT lines, each judged by name and NOT HELD, for the reasons of releases 4.3 to 4.9, which still hold: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done); docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (a database swap-limit restore); docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (a database swap-limit restore); docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md (a database swap-limit restore) - this range's installer change touches none of them (git diff -- cpt-studio/ops/install.py, 1 file changed, 71 insertions(+), 21 deletions(-): no moved line naming QUILLMD_VHOST, db_cgroup or swap); no POSSIBLY HELD line
- MAIN_DIFF (reading 1): main_diff_r50.sh /opt/meddoc-pro/.worktrees/cpt-opus56-followup-20261222 b3d1b21b71e4e55db1c7a614e09a14a6e685d77e origin/main --fetch at 2026-12-22T10:47:19Z: fetch rc 0, origin/main b3d1b21b71e4e55db1c7a614e09a14a6e685d77e, the line after `diff rc` 0 (console /home/claude/cpt-r50-act-20261222/release/act/main-diff-r50-20261222T104719Z.console, sha256 2173fb2863ce7c69)
- OWNER_TOLD: 2026-12-22T10:30:07Z (line 27241 of the session's transcript, the last message of its turn, 2949 characters, sha256 6e7aff2f6f98e908f2049c030c465a72ae365dd17f86fcb62d2c6282f6b3c00e, its text kept at /home/claude/cpt-r50-act-20261222/lead/told/told-1.md)
- OWNER_REPLY: none - no message from the owner after the told message (line 27241, 2026-12-22T10:30:07Z) in the transcript read through line 27314 at this fill (the reader positive-controlled: from line 1 it reads the owner's 2 messages of the session)

## Baseline (read-only, `2026-12-22T10:47:17Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r50.sh are binding)

baseline_r50.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r50.sh, baseline_diff_r50.sh and
post_check_r50.sh hold the declared baseline file to this block byte for byte). Its chain, release 4.9's baseline_r49.sh at
its pin and the chain under it, and baseline_r50.sh itself judged the swap limit in this reading (db_cgroup memory.swap.max
0 and memory.max 536870912, exit 0: release 4.5's act report):

    read_at 2026-12-22T10:47:17Z
    transaction_read_only on
    encounters 243
    revisions 244
    source_files 237
    contexts 106
    routing_runs 116
    provider_runs 678
    provider_runs_sent 642
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 3276
    reports 209
    jobs 848
    jobs_active 0
    users 23
    memberships 21
    workspaces 10
    login_attempts 268
    reference_sources 10
    reference_facts 81792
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
    run_participant anthropic coding_checker succeeded 176
    run_participant anthropic coding_reader succeeded 176
    run_participant anthropic date_reader succeeded 1
    run_participant anthropic date_viewer succeeded 1
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic quote_check succeeded 1
    run_participant anthropic specialty_pages succeeded 16
    run_participant anthropic specialty_ref succeeded 4
    run_participant anthropic specialty_text succeeded 16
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
    encounter_state awaiting_answer 12
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 10
    encounter_state no_codes 4
    encounter_state other_specialty 2
    encounter_state ready 124
    encounter_state ready_for_review 8
    encounter_state reviewed 35
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 176
    run anthropic coding_reader succeeded t f 176
    run anthropic date_reader succeeded t f 1
    run anthropic date_viewer succeeded t f 1
    run anthropic interpretation succeeded t f 3
    run anthropic quote_check succeeded t f 1
    run anthropic specialty_pages succeeded t f 16
    run anthropic specialty_ref succeeded t f 4
    run anthropic specialty_text succeeded t f 16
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
    job code succeeded 176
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
    last_audit coding.round_done 2026-12-22T07:34:14Z 11583
    account amir human t owner t
    account ara human t reviewer t
    account brose human t reviewer t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-anesthesia human t owner t
    account owner-bariatrics human t owner t
    account owner-eyes human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account penayati human t reviewer t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-anesthesia agent t reviewer t
    account review-agent-bariatrics agent t reviewer t
    account review-agent-eyes agent t reviewer t
    account review-agent-neuro agent t reviewer t
    account review-agent-ortho agent t reviewer t
    account review-agent-vein agent t reviewer t
    reference_source cms-anesthesia-base-units-2022 cms-anesthesia-base-units 2022 276 40a09bcd128dd18569a0a01e4fc4cffe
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
    current_context_by_version none 155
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
    studio_codinground 194
    studio_codinganswer 30
    studio_codedecision 40
    studio_exportartifact 22
    jobs_code failed 18
    jobs_code succeeded 176
    runs_coding coding_checker succeeded 176
    runs_coding coding_reader succeeded 176
    interpreter_holds_standing 0
    categories 7
    category anesthesia fable-coding@1 present
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category ophthalmology-eyes fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
    workspace anesthesia Anesthesia present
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
    member owner-anesthesia anesthesia Anesthesia owner t
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner t
    member owner-eyes ophthalmology-eyes Ophthalmology_(eyes) owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member penayati gastroenterology Gastroenterology_Associates_of_Beverly_Hills reviewer t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-anesthesia anesthesia Anesthesia reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-eyes ophthalmology-eyes Ophthalmology_(eyes) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest c3bb9b420b6c420fea96ad8c7be8f310248b8f60deba2982cfa31936ed1d6936
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 15
    audit_event answers.recorded 24
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event bulk.date_queued 1
    audit_event bulk.file_sent 1
    audit_event coding.round_done 176
    audit_event coding.round_failed 18
    audit_event coding.round_queued 194
    audit_event context.changed 17
    audit_event decision.recorded 103
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 243
    audit_event encounter.service_date_corrected 2
    audit_event encounter.service_date_needed 1
    audit_event encounter.service_date_read 1
    audit_event export.created 22
    audit_event export.reused 2
    audit_event member.password_changed 7
    audit_event operator.member_added 6
    audit_event operator.password_reset 3
    audit_event operator.specialty_added 2
    audit_event operator.viewed 134
    audit_event operator.workspace_created 3
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.count_failed 12
    audit_event provider.counting 379
    audit_event provider.finished 642
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 642
    audit_event quotes.checked 1
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 16
    audit_event specialty.code_it 4
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 1286
    r1_table studio_accessrecordrepeat 85
    r1_table studio_securityevent 42355
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 22
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 154
    encounters_round_state_outside_eight 2
    jobs_code_active 0
    table_rows studio_encounter 243
    table_rows studio_providerrun 678
    table_rows studio_codinground 194
    table_rows studio_accessrecord 1286
    table_bytes studio_encounter 311296
    table_bytes studio_providerrun 19726336
    table_bytes studio_codinground 2310144
    table_bytes studio_accessrecord 1630208
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-21T19:17:06Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 2535,2170,1835,1774
    table_rows studio_codinganswer 30
    table_rows studio_user 23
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
    r41_column_set studio_codinground.specialty_check 20
    r41_password_others fedb47faa417f6e44820ff5ceeed0a46dbb7f62c23be07fa05277151b581e9df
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
    r42_access anesthesia none
    r42_access bariatrics-weight-loss none
    r42_access bariatrics-weight-loss on
    r42_access gastroenterology none
    r42_access gastroenterology on
    r42_access neurosurgery on
    r42_access ophthalmology-eyes none
    r42_access orthopedic-surgery none
    r42_access orthopedic-surgery on
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 42276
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
    r45_column_set studio_codinground.page_facts 28
    r45_drafts_checked 0
    r46_access 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde none
    r46_access 187a392d-29a7-4852-850d-16b61a2eba13 on
    r46_access 22d897fa-f6b7-4ebf-80ec-d33ba181b236 none
    r46_access 49680997-2a2e-450b-8140-5109105f95bc on
    r46_access a2ce9b87-5a80-46fa-89f7-8eb30b18e527 none
    r46_access a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d on
    r46_access ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 on
    r46_access c19e918c-e640-4a8d-b11a-c27723bc861d on
    r46_access d5b0242e-83cc-44dd-b2c7-d7c3f10996aa none
    r46_access ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 none
    r46_workspace 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde bariatrics-weight-loss
    r46_workspace 187a392d-29a7-4852-850d-16b61a2eba13 bariatrics-weight-loss
    r46_workspace 22d897fa-f6b7-4ebf-80ec-d33ba181b236 orthopedic-surgery
    r46_workspace 49680997-2a2e-450b-8140-5109105f95bc orthopedic-surgery
    r46_workspace a2ce9b87-5a80-46fa-89f7-8eb30b18e527 gastroenterology
    r46_workspace a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d vascular-surgery-vein
    r46_workspace ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 gastroenterology
    r46_workspace c19e918c-e640-4a8d-b11a-c27723bc861d neurosurgery
    r46_workspace d5b0242e-83cc-44dd-b2c7-d7c3f10996aa anesthesia
    r46_workspace ff9fa40e-fcc2-40b2-87d0-ee74f24089c5 ophthalmology-eyes
    r46_password_others c153d3ddb5c7f4d366f5c469d50d2f92fc7642f0d1d64370db5e3700b1fb0e06
    r46_password_set owner-eyes usable
    r46_password_set review-agent-eyes usable
    r46_password_change owner-eyes f
    r46_password_change review-agent-eyes f
    r48_password_others 006fc64f452d840b0d0ebfadd4b587c7586c4e174c8993b7fc9e68c4d87d151e
    r48_password_set owner-anesthesia usable
    r48_password_set review-agent-anesthesia usable
    r48_password_change owner-anesthesia f
    r48_password_change review-agent-anesthesia f
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r50.sh holds it before app
and post_check_r50.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:b3d1b21b71e4;
  converter replaces release 4.9's converter with the revision's image.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made); the containers web and worker replaced
  9150 -> 9151, each given the nine names of "Coding models at install:" beside release 4.9's seven feature settings, and
  nothing else moved in either environment but CPT_STUDIO_RELEASE_SHA, the image's own, which names the revision
  (CPT_STUDIO_CONCURRENT_DOCUMENTS 8 and CPT_STUDIO_DOCUMENT_CEILING_USD 25 as before); the worker started with the same
  memory cap and swap (2560m) and every other limit of either container release 4.9's; quillmd-cpt's upstream to 9151
  (STAGE_9151); release 4.9's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and their reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r50.py's list, which pre_app_r50.sh,
baseline_diff_r50.sh and post_check_r50.sh all carry - are not compared by number; post_check_r50.sh alone sets aside
r4_table studio_billingaccount (judged there: 0 with billing off) and judges dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r50.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r50.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r50.py
before app and post_check_r50.sh after it take it as a count that may only fall (a rise DIFFERS). Release 5.0 declares no
row (it adds no migration, imports no reference data and provisions nothing), so every other row of the reading is
unchanged - the studio migrations (32, 0032_codinground_page_facts last), release 4.2's dictation rows (content types 17,
permissions 68, the indexes as read), release 4.3's other five bulk rows, release 4.4's rows, release 4.5's rows, release
4.6's rows (every workspace's Dictation switch row and category, workspace by workspace - r46_access and r46_workspace; the
eyes accounts' password rows), release 4.8's rows (the anesthesia accounts' password rows and every other account's digest -
r48_password_*), the reference sources and their facts (10 and 81,792 after release 4.8's act) - and the clinical counts -
encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and the members and accounts as
before (a password changed in the window is a finding).

## After the install: the live check (ordinary use, not a phase)

After post_check_r50.sh ends `post-check exit 0`: `live_check_r50.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.9's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk, read
first as the agent and held to that count; the review dialog's hidden page paragraph; release 4.6's plain page words, its
upload name rule and the shell's accept list; release 4.7's quote check words; release 4.8's anesthesia words) - every word
cut from the revision's own app.js, never retyped. /api/session with the revision's client header (customer-2026-12-19) 200
and release 4.7's (customer-2026-12-18) 409 client_outdated: the client build does not move, so a page of release 4.9 left
open goes on working. The shell names the revision's hashed app.js and styles.css with billing.js, bulk.js and bulk.css, and
the revision's hashed dictation.js and dictation.css are read by their URLs - HEAD, signed out: no page the agent may open
names them - each 200 and immutable, each release 4.9's own name, none moved (app.js e30ab05107cb, styles.css f1352056d7d6, dictation.js 2b4f351fcbc5, dictation.css 44daf502d3e1, bulk.js c1a2cd1d86f9, bulk.css 1d0a0cce8f8f - each the md5 (first 12) of the revision's blob, recomputed at this fill). The live check opens no
document and sends nothing new as the GI agent: no route was added, and the GI agent sends no POST but its own sign-in and
sign-out. It does not see a coding model - the nine are the post-check's, read in app's receipt and in both containers -,
nor the admin site's Spending page, which only an operator may open. No live walk is planned: only a paid coding round would
show the new model at work, and its paid end-to-end runs are the paid tests on their test copies (PAID_CHECKS_RESULT), never
a real doctor's visit (AGENTS.md: production verification); no account the lead can sign in with on live may dictate
(release 4.4's act report; D689). The post-check log it takes is the newest post-check-r50-<stamp>.log in act/ (release
4.6's review, R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r50-act-20261222/release/live_check_r50.py --tree
<act>/cpt-studio --revision b3d1b21b71e4e55db1c7a614e09a14a6e685d77e --mode live --agent-credentials <the GI agent's flat file> --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r50.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 4.9 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones; every account's password hash, membership and workspace; the
studio and dictation migrations; release 4.2's dictation tables, their rows and every workspace's switch row; release
4.3's bulk rows; release 4.4's, release 4.5's, release 4.6's and release 4.8's rows; every reference source and its facts;
the stored codes, reports and exports (no export made, no stored PDF made again at install); the seven feature settings; the
coding figures; the client build and every static file; the speech key's copy and the coder's copy (unrotated; read only by
the application's own loaders: app's two checks of their form, the worker, and the one free token count); every variable of
the web's and the worker's environment but the values of the coding models that move and CPT_STUDIO_RELEASE_SHA, the image's
own - no name added and none taken out; every limit of the web and the worker; nginx's quillmd vhost and every co-tenant;
the database container; /etc/cpt-studio/; release 4.9's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; the free token count of claude-opus-5-6
with the installed key answered, and PRE-APP PASS, before app (no migration pending, release 4.9's pair on 9150 with 8
documents at once and its worker the declared 2560m cap, no job queued or running, release 4.6's and 4.8's rows as their use
left them); verify ok; post-check exit 0 (no row moved but the set-aside ones; THE NINE CODING
MODELS as declared in app's receipt and in both containers, none missing, none more; the seven feature settings in the
receipt and both containers and neither check's effort; the coding figures 8 and 25; the worker's memory cap and swap the
declared ones; every workspace's switch row as before; release 4.9's pair replaced 9150 -> 9151); live check exit 0; the
access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.9's pair serves throughout; the new converter speaks the converter's protocol -
  release 4.9's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r50.sh switch-back` to release 4.9's kept pair, its web on 127.0.0.1:9150 (`--provider-mode disabled
  --coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after
  switchback_read_r50.sh and a recorded decision; quillmd-cpt back to STAGE_9150. Nothing of the database is undone - there
  is no migration, and no row of release 5.0 needs one. Its limits, told to the owner before the commit:
  1. release 4.9's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent; it
     codes 8 documents at once and runs its worker under 2560m, as before;
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); an unknown read of the specialty check or of the quote check does not. Release 4.9 runs the date stage, so
     a batch waiting for its date never refuses it;
  3. THE MODELS GO BACK WITH THE PAIR. The switch-back gives release 4.9's web and worker the line "Coding models before"
     above, release 4.9's own nine read from its own installer in git - refused before anything starts if they cannot be read -,
     and its receipt records them (`coding_models`): every send this release moved is asked of claude-fable-5-2 again, at Fable
     5.2's price and reserve. The reader, the checker and the quote check of a document's own round stay on claude-opus-5-6, as
     release 4.9 has them. So a switch-back undoes this release's change of models and no other: it is no way back from
     claude-opus-5-6 for a document's own round;
  4. every document being coded, or queued for coding, stops: the switch-back's close ends every round release 5.0's pair had
     queued or was coding, and each goes on only by a person's Resume, or by Try again where a reading of it had failed. A
     document of a bulk upload still waiting for its date of service is not stopped: release 4.9's worker reads the date and
     codes it by itself. A first reading already finished is kept, and the second reading
     goes to the model that made the first (release 4.9's jobs.py, R49-4): an anesthesia round, or a round after an answer,
     whose first reading was finished on claude-opus-5-6 has its second there too; one with no finished reading is coded on
     claude-fable-5-2. A paid quote check is kept whichever model made it; an anesthesia round's, if it was not made yet, is
     asked of claude-fable-5-2;
  5. A SPECIALTY CHECK UNDER WAY IS BOUGHT AGAIN. Release 4.9 finds a read of the specialty check only under the model it
     asks now (its studio/specialty.py _kept: the whole request, the model's name in it). So a document stopped in the middle
     of its check - a read finished on claude-opus-5-6, or sent there and never answered, and no decision recorded yet - has
     that read sent and billed again on claude-fable-5-2 when a person resumes it or tries it again: at most the check's
     three reads, never a coding read. The member sees only the wait; the Spending page counts both. A decision already
     recorded stands, whichever model made it, and is not asked again;
  6. a done round keeps its codes, and each stored run its model's name and its own model's price (both releases price both
     models); the Spending page's first paragraph reads release 4.9's words again; an open page goes on working (one client
     build on both sides, no reload); release 4.9 codes anesthesia, so no anesthesia round is failed and no anesthesia
     practice closed (install.py CLOSE_STAGES reads the modes the earlier image codes).
  switchback_read_r50.sh lists the runs and rounds of limits 2, 4 and 5 by id before the decision.
- An app that did not end exit 0, or whose log has no exit line: its receipt first, then ops/INSTALL.md's Recovery notes for the
  state it names - a new pair that already serves is kept and app run again; rollback-app, by hand through the door, only for
  the layouts named there, the database judged row by row first (RUNBOOK-r50.md item 12).

## Known limits

- **Only what was tested moves (R49-2), but for one round**: the one made after a corrected date of service takes the answered
  rounds' setting, and their texts but for the date, and was not tried itself. The bulk upload's date reads and the document search stay on claude-fable-5-2
  because nobody has tested them on claude-opus-5-6; each moves later by a reviewed change of its one line and its own paid
  test. Dictation's note writer is no part of this order.
- **What the paid tests did not try**: one run each is one sample, and every document was made up. Not tried on
  claude-opus-5-6: a round made after a corrected date of service, a round after an answer whose record is a scan, a second
  answer on one document (D1271), an answered round of a gastroenterology, vein or eyes practice, and an anesthesia record
  complete enough for its code to be released in its first round (each of the four tried asked a question first);
  PAID-CHECKS.md names what each test holds.
- **Poor scans were tried little on claude-opus-5-6.** Of 20 made-up documents sent to it as pictures or drawn words, 200 dpi
  scans among them, 18 were right, one was held with no need (with one wrong diagnosis released) and one wrong code was
  released, which Claude Fable 5.2 had released too (D1279). A faint 150 dpi scan, skewed 3 degrees, and a photo taken with a
  phone were then sent once each, on a test copy (D1284): both were read right, the keyed code and its diagnosis ready and
  nothing else (D1285). They are one one-page note; handwriting, dense tables and small print on such a page were not tried
  on it. The page's own warning about a scan is made without a model.
- **A document in line at the switch goes to the new models** for what it has not yet paid for. pre_app_r50.sh requires no
  job queued or running, so this is a document sent in the minutes between its reading and the switch, against the stay-off.
  What it has paid for is kept: a read of the specialty check or of the quotes whichever model made it, and a first reading,
  whose second goes to the same model (R49-4), so no round is read by one model and checked by the other.
- **One document's rounds can be two models' work**: a round made after this install is asked of the models of the line at
  install, whatever model made the rounds before it.
- **A declined request falls back to other models than before**: the API may retry a declined Claude Opus 5.6 request on
  claude-opus-5-5, claude-opus-5 or claude-opus-4-8, where Fable 5.2's targets were claude-fable-5-1, claude-opus-5 and
  claude-opus-4-8 (cpt-studio/studio/fable/catalog.py). Such an answer is recorded as a fallback's and read like any other,
  as in release 4.9.
- **The 30-day average mixes both models for a month**: the Billing page's "AI cost of one document" row (seen by nobody while
  billing is off), and any range of the Spending page that reaches back before the switch, hold work of both. Neither is the cost of a document under this
  release until the last document coded before the switch is 30 days old.
- **The switch-back's limits above** are read in release 4.9's code (its settings.py, jobs.py, specialty.py, quotecheck.py
  and pricing.py), and never made on the live host.
- **The live key's access to claude-opus-5-6** was read by release 4.9's act on 2026-12-22 at 05:01:16Z, answered; by 07:31Z
  four sends of live coding had been answered by the model (D1276); and the key has not moved since the act. It is read once
  more before app because the read is free and what it guards is every practice: were the account refused the model, release
  4.6's named hold would stop coding everywhere until the account has access and an operator releases it - and a switch-back
  would not help, because release 4.9's own reader and checker ask the same model. No script of the package makes the count
  or would say it was not made. The account's rate limits for the model are its own and unread here: over them a document
  fails as "The coding service is busy", for a member to try again, as in release 4.9.
- **A scan that carries one machine-readable line** (a fax header, say) shows that line as the quote of every code and
  diagnosis, and the second reading of the page image is not made for it, because a line with a citation is never read again
  (cpt-studio/studio/pagecheck.py, reads_again). The codes are not made from the quotes. Seen on live on 2026-12-22 and
  there since release 4.7 at least; release 5.0 leaves it as it is, and the next change is to repair it (D1277).
- **Release 4.9's own limits that still stand**, said here again. A document that the specialty check stopped and a person sends on
  with Code it is coded by Claude Opus 5.6 whatever it holds: tried in an anesthesia practice alone (two records, D1273). The word
  "Opus" standing alone is not taken out of a customer's page: studio/customer.py replaces "Fable", "Claude Opus 5.6" and
  "claude-opus-5-6" by "the system" and leaves "Opus" or "Opus 5.6" as written; the review is never told its model's name, and no
  answer is known to have written it. No real doctor's document was paid-checked. Release 4.9's limit of two models on one
  document that gets a question or a corrected date ends here for a document sent after the switch, and no moved send reserves
  more than it did.
- **The first live document answered so far changed its family of codes** between its first round, on claude-opus-5-6, and its
  answered round, on claude-fable-5-2 (D1274). Which family is right is not known; the family check (D1275) shows only that
  claude-opus-5-6 follows such an answer on two made-up notes.
- The anesthesia owner signed in and set their password on 2026-12-22 at 07:11:55Z (D1279): the first sign-in of release 4.8's
  provisioning is no longer waited for.

## What is not claimed

- That Claude Opus 5.6 does any of these steps well on a real doctor's document: its paid evidence is made-up documents
  (PAID-CHECKS.md); the first real one is a member's.
- That it does them better than Claude Fable 5.2. The two stand side by side on the six records sent to an anesthesia practice
  alone, where each met the same keys (D1272, D1273); one of them, a nurse's sedation record, claude-opus-5-6's check stopped as
  "unsure" and Claude Fable 5.2's as another specialty's. The ten uploads of another specialty, the three answered rounds and
  the family check's four cases were held to their keys alone: no such check or round by Claude Fable 5.2 stands beside them
  (D1255, D1256, D1275).
- That the sends kept on claude-fable-5-2 would do as well, or badly, on claude-opus-5-6: nobody has tried them.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, or the paid tests until PAID_CHECKS_RESULT says
  so.
- That the live check exercises a coding round, or that any check of this act does: the act proves which model each send is
  told to use, never what the model answers.

## Stop conditions

Release 4.9's: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act under this declaration (After a
PRE-APP STOP); a coding model missing, extra or other than the declared line stops the act at its first preflight when the
revision's installer holds it, and is an UNEXPECTED line of the post-check when app's receipt or either container does; the
free token count of claude-opus-5-6 with the installed key refused, or not made, stops the act before app; an UNEXPECTED
line or any exit but 0 in the post-check or the live check keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the
new web in its first hour but /health/ is STOP AND JUDGE; an objection of the owner's to a told item stops the act before
the next phase up to app (after app, the lead decides the switch-back before the live check); MAIN_DIFF 1 stops before the
commit or the merge; a baseline reading that baseline_r50.sh judges SWAP RESET (its exit 5) is restored under its own ruled
act before any number of it is used.

## The window

STAY_OFF_FROM Tuesday 22 December 2026, 10:47 UTC = Tuesday 22 December 2026, 02:47 Pacific (PST), until the owner is told the install finished; WINDOW Tuesday 22 December 2026, 11:00 to Tuesday 22 December 2026, 13:00 UTC = Tuesday 22 December 2026, 03:00 to Tuesday 22 December 2026, 05:00 Pacific (PST) (the phases about 2 minutes on the test copy,
about 5 on live by release 4.9's act; the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-21T19:17:06Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r50.sh's read-only reading, exit 0 - read first: its exit file /home/claude/cpt-r50-act-20261222/lead/before-told/baseline-r50-before-told-20261222T091223Z.exit -, its stderr empty, read_at 2026-12-22T09:12:23Z - 1 h 17 min 44 s BEFORE the told message (10:30:07Z), as PLACEHOLDERS.md asks: /home/claude/cpt-r50-act-20261222/lead/before-told/baseline-r50-before-told-20261222T091223Z.txt, lines 332 and 333, sha256 0fcd59d5f3a2409b, its swap limit held): a daily at the same time of day (19:17:06Z) falls outside the WINDOW (2026-12-22T11:00Z to 13:00Z); the weekly ran Wednesday 16 December 2026 19:06Z and falls next on Wednesday 23 December 2026 19:06Z - outside the WINDOW; a maintenance's rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the owner told at 2026-12-22T10:30:07Z (line 27241 of the session's transcript, the last message of its turn, 2949 characters, sha256 6e7aff2f6f98e908f2049c030c465a72ae365dd17f86fcb62d2c6282f6b3c00e, its text kept at /home/claude/cpt-r50-act-20261222/lead/told/told-1.md); no changing phase up to app starts after the
window's end.
