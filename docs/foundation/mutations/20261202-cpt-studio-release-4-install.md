# Prospective declaration: CPT Studio release 4 (706f9221a313 to 10120c4399f6), the owner's new customer dashboard and operator console, with billing ($8.00 a document, payments recorded by an operator, no payment company) built and OFF at this install, installed blue/green over release 3.2 with the site kept online: migration 0029 (five new tables), billing off, release 3.1's AMA line and D481's first-password fix riding, the web switched from 9151 to 9150, nobody signed out

<!-- Drafted 2026-12-02 by release 4's package builder (PLAN.md 6.4), filled by the lead and committed as docs/foundation/mutations/20261202-cpt-studio-release-4-install.md - the
directory the ruled-act gate reads (docs/deploy-reports/ is evidence only). Every upper-case name in double braces is a placeholder
(PLACEHOLDERS.md says who fills it and from what read); act_r4.sh refuses the committed declaration while one is left.
The binding lines below (Revision to install, the pair this act replaces, the act checkout in parentheses, The package as
run, Feature settings at install, Billing at install, Payment mode at install, Billing settings at install, the Approved
lines - none here: billing is off; a later act's, with enforce -, the stages, the Baseline block, the database
container's line below it and the database deltas table) are read by act_r4.sh, pre_app_r4.sh,
baseline_diff_r4.sh and post_check_r4.sh in exactly these forms: tests/t_docs_r4.py holds this draft to them. -->

Authority: the owner's D477 (their two designs and the flat $8, "run parrel agents and do it"), D478 (no payment company:
operator-recorded payments), D479 (credit worked out from payment history; an unpaid monthly bill pauses uploads 15 days
after it is due; no sales tax; the AMA line), D481 (the first-password fix), D508 (finish release 4 now), D509 (payment
reversal: "do what ever you need to do for securoity and custimer quality"), D513 (hold the four open options, publish
the new dashboards soon), D524 (release 3.2 installed, 2026-12-02: the running pair this act replaces), D526 ("Run new
dashbard jobs if everything is ok to start it": release 4 to its install, billing OFF by R4-26 (3)), the lead's R4-1 to
R4-8 and R4-19 to R4-26 (/home/claude/cpt-r4-20261130/lead/R4-LEAD-DECISIONS-1.md
to -3.md) and the plan's R4-9 to R4-18 (/home/claude/cpt-studio-dashboards-20261129/plan/PLAN.md section 2, as D478 leaves
them; the lead's R4-21 (3) and R4-26 (3) cite its R4-18): a bare R4-n here is one of those, and the plan's R4-1 to R4-8
and R4-19 to R4-24, other rulings under the same numbers, are named "of the plan".
Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 3.2's installed revision to the revision)

- The full diff `78a1073eef2619a7f313bb53a50c73cf9c5b9e8f..10120c4399f64029656106fc668859cb72cb3e20` (main as merged into the integration branch - D526's merge - to the
  merge commit) and `706f9221a31307a2a6e29f41cce1863a51a2a84f..10120c4399f64029656106fc668859cb72cb3e20` (release 3.2's installed revision, the running one, to
  the merge commit): 706f9221a313..10120c4399f6: 139 files changed, 36916 insertions(+), 1434 deletions(-); 78a1073eef26..10120c4399f6: 137 files changed, 36075 insertions(+), 1434 deletions(-) (the two between them are #1550's records of release 3.2's install) - its first-parent merges #1550 (78a1073ee, release 3.2's install declaration and its rulings: documents) and #1551 (10120c439, release 4); under cpt-studio/ 134
  files; deploy/ byte-identical (`git diff --quiet 706f9221a31307a2a6e29f41cce1863a51a2a84f 10120c4399f64029656106fc668859cb72cb3e20 -- cpt-studio/deploy`
  exits 0: expected 0); studio/jobs.py and studio/fable/** byte-identical to the coding path live runs
  (G3: `git diff --quiet 706f9221a31307a2a6e29f41cce1863a51a2a84f 10120c4399f64029656106fc668859cb72cb3e20 -- cpt-studio/studio/jobs.py cpt-studio/studio/fable`
  exits 0: expected 0 - release 3.2 changed both against release 3, its accuracy fixes, D514; release
  4 carries them unchanged through main's merge, so G3 is held against release 3.2's revision, never release 3's).
- What it carries: the customer dashboard and the operator console in the owner's two designs (lanes CU, CB, OP; S0's
  scaffold); billing (lanes BC, BS, SV, RL): one flat $8.00 a document, charged once when the document's first coding
  review finishes, held at upload; a prepaid balance with credit (R4-3's tiers) or a monthly bill (R4-4); the operator's
  acts in the console - a bonus, a refund, a method change, a credit limit, a payment received (R4-5), a payment or bonus
  reversed (R4-19, R4-20); the customer's "Add funds" request; release 3.1's AMA line and ® mark (R4-7) and D481's
  first-password fix (R4-8), merged into the integration branch at dd92266e2fae754fcf3b21313694867760b38f2c (release 3.1 at 179f0e97778c: the AMA line, R4-7) and 49a93860824118cfcbd695adcb272f245e69c331 (release 3.1's a0ab49f0fd22: D481's fix, on R4-8's terms) (release 3.1 was never installed
  alone: D496 held its PR #1547, and R4-26 (4) lets it go live with release 4); and release 3.2 (the accuracy fixes,
  ICD10 checker: D514 to D524), merged in with main by D526's merge - live already, so nothing of it changes here.
- Migration 0029_r4_billing (lane BC's): five new tables - studio_billingaccount, studio_billabledocument,
  studio_ledgerentry, studio_monthlybill, studio_fundsrequest - with their constraints and indexes, and nothing else: the
  image phase's gate reads it safe (migration_safety at 10120c4399f6: 24 migrations, all safe; 0029_r4_billing safe for its 19 reasons - five new tables no older revision reads, three indexes (writes are not refused) and eleven constraints on tables it creates: the installer's own migration_verdict at the revision);
  two foreign keys reference studio_encounter (its SHARE ROW EXCLUSIVE lock held until 0029's transaction commits,
  measured on the rehearsal: 3.4 s for the whole migrate).

Revision to install: `10120c4399f64029656106fc668859cb72cb3e20`, the merge commit of release 4's integration PR #1551
(feat/cpt-r4-dashboards-20261130 into main, through scripts/merge-pr.sh). Release 3.2's installed revision, the pair this act
replaces: `706f9221a31307a2a6e29f41cce1863a51a2a84f` (installed 2026-12-02, D524: image cpt-studio:706f9221a313 =
sha256:f1510e4bb15b2de139aae5927ceb30d12741e7b6930917bc1674ccad18be1014, its web switched 9150 to 9151; read before app
by pre_app_r4.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9151; anything else a PRE-APP
STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r4-act-20261202), every phase through /home/claude/cpt-r4-20261130/release/act_r4.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261202-cpt-studio-release-4-install.md -- python3 -B cpt-studio/ops/install.py --phase
<phase> --revision 10120c4399f64029656106fc668859cb72cb3e20 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r4.sh (release 3's), and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r4.sh compares the first eight at every phase and post_check_r4.sh its own
three and baseline_r4.sh, a difference a stop): act_r4.sh 7f9acdbb28047009, pre_app_r4.sh f4581416254fda96,
post_check_r4.sh 5c288b9f048e6fda, baseline_r4.sh 0da400d53e908a1d, baseline_compare_r4.py a8c191902f2d8b3a,
baseline_diff_r4.sh 95e9e2e507562a40, live_check_r4.py 5b0c06c6fb93ce3a, access_report_r4.sh 9333944cd0ff067f, and
the reads made before this commit, walk_check_r4.sh d0eed3125703987b and held_check_r4.sh 67bf4db19aa6f05f;
release 3.2's baseline_r32.sh 605403c8b1c255d2, release 3's baseline_r3.sh a95c983e48a9a210, release 2's baseline_r2.sh
dcf5401032366595, release 1's baseline_r1.sh
d5b0f7a51d3a615a, release 2 of the admin move's baseline_i.sh fb6ae0e5f0d96fa5 and install-judge/live_baseline_j.sh
791ef3b531021b6c, unchanged, each run by baseline_r4.sh only at its full sha256.

Only that paragraph binds the package: act_r4.sh and post_check_r4.sh read it from its first line to the blank line after
it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all`.
D-F-45 confirmation: not needed: AUTO_ANSWER off, as release 3.2 installed it (release 4 changes none of the four; ICD10
checker is release 3.2's fix 7, live since D524). The revision's installer names no CPT_STUDIO_CMS_FACTS: the CMS
reference facts stay off on live (settings.py's default; D506, D517).

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.

The billing mode is the act's ONE choice (R4-26 (3)), decided and told to the owner: `off`. `enforce` was the choice only
if the integration's series of refutation rounds (wf_e4c1a953-79c) ended on a round whose verified findings are all LOW;
it did not (round 4 of wf_e4c1a953-79c, on 242b06fac: eight verified findings, five medium and three low, all repaired (laneINT/r4/REPAIR.md); D526: round 4's five mediums, all repaired) - so the new dashboards and console go
live with billing dormant (G1: billing off behaves as release 3.2 with the new look), and billing is switched on later
by a declared act of its own once the money rounds end on an all-LOW round (that act's declaration names `--billing
enforce`, its settings line, one approval line for every open synthetic practice and the enforce rows; this package's
enforce branches - billing-grant, the walk, the post-check's and the live check's - stand tested for it, and the parts
this act's scripts pin to this act are named in RUNBOOK-r4.md, Billing on later). The payment mode is `none` (D478): the revision's installer takes no payment
argument at all (act_r4.sh refuses one that names `--payment-mode`), the secrets phase does not run, no payment
credentials file exists or is mounted, and no payment smoke runs. act_r4.sh holds the three billing lines and the
approval lines together at every phase, as post_check_r4.sh reads them (one mode, the revision's price, no approval with
off, at least one with enforce and each one billing-grant takes - the revision's own installer reader, its
declaration_names, asked about each, so an approval line inside a fence or an HTML comment, which approves nothing
there, is a slip too): a slip stops the act at its first preflight.

The stages, the revision's HTTPS template rendered as install.render does it for each web port: STAGE_9150
`3532f50c8f7420c415962195be7635748d97d4b9c423df5d8190ba7fe12e578d` and STAGE_9151 `57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19` (app's S3 writes STAGE_9150: release 3.2's web serves 9151, its own app
having switched 9150 to 9151; pre_app_r4.sh holds STAGE_9151 to quillmd-cpt before app, the stage live is served
through now, and both digests to the revision's HTTPS template rendered for each port by its installer's own render
(cut from the act checkout's install.py), so a digest swapped or wrong stops the act before anything changes: package
review round 3, PKG-r3-1-1, and round 4, PKG-r4-1-0).

Held declarations (DEPLOYMENT_RUNBOOK 2.5): held_check_r4.sh on `706f9221a31307a2a6e29f41cce1863a51a2a84f..10120c4399f64029656106fc668859cb72cb3e20`:
exit 0, 'possibly held: 2' - two READ IT lines and no declaration held, each judged here by name: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, a static file of another product behind its own vhost: it names no runtime file of this range; not held) and docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (the database container's swap limit restored in place on 2026-11-30, no code; not held); every other declaration that names a runtime file of the range names only ancestors of the running revision (read on the merge-commit worktree, and again on the records tree carrying 2026-12-02's swap restore and continuation: the same two lines) (each POSSIBLY HELD or READ IT line judged here, by name).

## What the owner and members see after the install

- The new customer dashboard (cpt.quillmd.com) and the new operator console (admin.quillmd.com) in the owner's designs:
  words, buttons and rules from today's code wherever a design is silent, narrower or contradicts a recorded rule (R4-6:
  no capability lost; the content gate, the 404 rule, the 503 wording, closed practices reading on, all kept).
- Billing off (this install): none of the billing surfaces (the session's billing null, its addresses 404) - no Billing
  view or menu entry, no price at upload, no balance, bill or ledger; on the console the Billing pages answer 404 to an
  operator as an unknown address does, neither menu names Billing, and the workspace's Billing card and the document's
  charge line draw nothing (G1); every practice uploads and is coded as today, and nothing is charged. Billing switched
  on later, by its own declared act (R4-26 (3)), brings the Billing view and entry
  in every role's menu, "$8.00 per document" at upload, the balance, the credit in use, the monthly bill, the ledger and
  its CSV, an owner's "Add funds" request, the console's Billing pages and acts, and one welcome bonus for every open
  synthetic practice (R4-18) - none of it at this install.
- Release 3.1's AMA line ("CPT® is a registered trademark of the American Medical Association. CPT © 2026 American
  Medical Association. All rights reserved.") in both footers, the sign-in, About, Export, the review dialog, both PDFs,
  the record bundle and the practice export, with ® after "CPT" where it names the code set - live with this release
  (R4-26 (4)); the owner is told before the install and may hold it back (told 2026-12-02T20:41:58Z (the transcript's time), in one message, the last of the lead's turn (D536; its words kept in /home/claude/cpt-r4-20261130/decl/owner-told.md): 'The AMA line goes live in the footers, PDFs and exports. If you want it held back, say so and I'll stop before the switch. A hold costs time: the line is built into the code with no on/off setting. Holding it back means a new version without it, and that version needs its own tests and rehearsal (hours) before this install.'): the line is one constant of the
  revision with no setting, so a hold needs a revision without it, and this install waits for that revision.
- D481's fix: a new user's forced first password change, once made, goes on to the dashboard (/ for doctors, /ops/ on the
  console) instead of staying on the change page.
- Nobody is signed out; a customer page open on release 3.2's build (release 3's page, its client customer-2026-11-28) is
  answered 409 and asks to reload - it shows
  "CPT Studio was updated — reload the page to continue." and a Reload button, and waits for the click (it never
  reloads itself); the reload opens release 4's page.

## Cost and time

No paid AI send in the act: with billing off the live check uploads nothing (release 3's read-only walk over the recorded
walk document), and R4-23 of the plan holds - the coding path is byte-identical to release 3.2's, so there are no
accuracy pairs (the walk's one paid send belongs to the later act that switches billing on). The window: Wednesday 2026-12-02 21:30Z to Thursday 2026-12-03 01:00Z (Wednesday 2 December 13:30 to 17:00 Pacific, PST) (UTC and Pacific),
about 30 minutes, placed away from the maintenance due times (last_maintenance_daily 2026-12-02T19:07:38Z and last_maintenance_weekly 2026-12-02T19:04:38Z: the next daily about 2026-12-03T19:07Z, the next weekly about 2026-12-09T19:04Z). App starts within
15 minutes of PRE-APP PASS; when it has not, a preflight and pre_app_r4.sh run again first, each under one new TAG,
pre_app_r4.sh at once after its preflight (act_r4.sh refuses app more than 900 s after the PASS it runs on, and on a
preflight more than 900 s older than that PASS: D-X-78 (b), release 3's rule).

## Measured before this declaration

- The rehearsal (PLAN 6.3, gate G13) on the integration PR's head c536981ecff7809225afa02bbbb23e9250f3e2b6: PASS - rehearsal_r4.sh all on c536981ecff7 (r0 release 3.2's 706f9221a313), 2026-12-02 18:28:22Z-18:32:14Z, exit 0: 18 GATE PASS and 0 FAIL across both logs; billing 10 gates passed, 0 failed; X4 PASS; back and again 0 failed; every load sample 200 (13, 59, 73 and 300 samples); MIGRATE_SECONDS 3.4 s; CODING_PAUSE_0 4.4 s; by hand before teardown: baseline_r4.sh's release-4 statements (R4_INDEXES_AFTER 23, 0 invalid; the rows by kind equal to the harness's own count line) and post_check_r4.sh's walk reading (67 statements cut from the script, exit 0, every row U1's), again's U4 gate read twice and equal; teardown exit 0, no container left; its forward ran --billing enforce, which exercises 0029, the switch and every billing path - --billing off, this act's own mode, was not rehearsed (RESULT.md's 'Not rehearsed': the same pair with billing's hooks inert, held by the suite's G1 tests; the off branches of the post-check, the live check and the scan by the package's tests) (every
  automated step exit 0 and every gate passed: anything else stops this commit; RESULT.md in
  /home/claude/cpt-r4-20261130/rehearsal-1, its sha256 9a98b5182741b4a9e95435135173f299f0603121444710c3bbb56b613430b745); it stands for the merge commit when `git diff --quiet
  c536981ecff7809225afa02bbbb23e9250f3e2b6 10120c4399f64029656106fc668859cb72cb3e20 -- cpt-studio scripts` exits 0 (0).
- The final full suite on the merge commit (SUITE_RESULT): three runs on 10120c4399f6 (worktree cpt-r4-final-20261202, detached, clean) under suite slot 2. Run 1, 19:53:03Z-20:27:11Z, not whole: nine browser launches failed (test_frontend 1, test_lists 1, test_session_news 1, ops' test_bench 6: headless Chrome exiting SIGTRAP at launch, node's WebAssembly out of memory); cause named from the logs - the lead's copy of the merge suite's harness lacked its bin/node shim, which lifts the 6 GiB soft address-space cap for node and the browsers it starts (restored byte-identical; test_session_news alone then 5 of 5). Run 2, 20:30:10Z-21:05:38Z, not whole: one race test, test_second_factor's PendingFailureRaceTests (six of eight concurrent wrong second-factor posts met a Postgres deadlock in studio/session_store.py's lock_accounts on studio_user); cause named - a pre-existing lock-order race in release 1's session store, byte-identical at release 3.2 and here (recorded for the owner's pending list, D537). Run 3, 21:06:54Z-21:42:21Z, whole: Django 118 modules, 3,054 tests, all green (1 skipped: test_fable_document's LibreOffice test, no soffice here); ops serially as the CI script runs it 1,333 OK (1 skipped: no ICD-10 archive named, as on CI); verification 41; app.test.cjs 283 of 283; billing.test.cjs 105 of 105; test_walk.cjs 166 of 166 with Playwright and 113 (13 skipped) as CI runs it; the CI script's own checks 19 of 19; the walk's browser tests among it
  (`ops/test_walk.cjs` with Playwright, 0 failed, 0 skipped: run 3, ops/test_walk.cjs with Playwright on 10120c4399f6: # tests 166, # pass 166, # fail 0, # skipped 0, # todo 0, # cancelled 0 (the CI script's browser floor at the merge commit: 164)); the merge commit's CI runs - CI,
  cpt-studio (scripts/ci/verify-cpt-studio.sh, with pip-audit) and secrets-scan - by full SHA and by branch
  (read 2026-12-02T20:35:49Z by full sha and by branch main filtered to the sha, both views equal: cpt-studio (push) completed success, run 46956857613; CI (push) completed success, run 46956858110; secrets-scan (push) completed success, run 46956857644 - three of three, one per workflow of .github/workflows at the merge commit).
- The package's own tests (TESTS.md): run_tests.sh against 10120c4399f6: 12 of 12 tests exited 0, 662 of 662 checks passed (2026-12-02T20:39Z; summary release/scratch/test-work-20261202T203908Z/summary.txt, sha256 first 16 ba9278fd97d0f935); run_mutants.sh: 79 of 79 mutants caught, the package's own scripts sha256-equal before and after (summary release/scratch/mutants-20261202T201403Z/summary.txt, sha256 first 16 4f84666658d85c38); the package review: five rounds, four lenses each (truth, scripts, safety, owner), until a round found no high or medium (PLAN 6.2): round 1, 34 real findings; round 2, 23 (one high); round 3, 7 (two medium); round 4, 5 (one medium, PKG-r4-1-0, its probe re-run by the lead: pre-round PRE-APP PASS, repaired STOP); round 5, 5, all low - each repaired with a test that failed first on the package before its repair (REVIEW-REPAIR-R1.md to -R5.md).
- The walk's practice, read with walk_check_r4.sh at the baseline: walk_check_r4.sh 6c450473-ceb7-4f06-8660-d5794a3cb777 (gi-01), 2026-12-02T21:43Z beside the baseline, exit 0: walk_recorded gi-01, walk_encounter present, practice gastroenterology, made by its agent member review-agent (walk_created_by review-agent agent), walk_rank 54 (inside the live check's five pages of 50), walk_workspace_id ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 open and synthetic: WALK DOCUMENT OK.

## Baseline (read-only, `2026-12-02T21:42:58Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r4.sh are binding)

baseline_r4.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r4.sh, baseline_diff_r4.sh and
post_check_r4.sh hold the declared baseline file to this block byte for byte):

    read_at 2026-12-02T21:42:58Z
    transaction_read_only on
    encounters 226
    revisions 227
    source_files 220
    contexts 106
    routing_runs 116
    provider_runs 599
    provider_runs_sent 563
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 2839
    reports 209
    jobs 809
    jobs_active 0
    users 12
    memberships 10
    workspaces 3
    login_attempts 202
    reference_sources 2
    reference_facts 34665
    studio_migrations 28
    studio_migration_last 0028_r3_run_lookups
    studio_providerexchange 264
    studio_toolcall 173
    studio_findingconfirmation 0
    studio_passagesource 3
    studio_referencepassage 62
    studio_memberanswer 29
    studio_memberanswerrevocation 6
    studio_operatorgrant 2
    studio_operatorrevocation 1
    studio_workerbeat 1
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
    run_participant anthropic coding_checker succeeded 156
    run_participant anthropic coding_reader succeeded 156
    run_participant anthropic interpretation succeeded 3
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
    encounter_state awaiting_answer 7
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 7
    encounter_state no_codes 4
    encounter_state ready 119
    encounter_state ready_for_review 8
    encounter_state reviewed 33
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 156
    run anthropic coding_reader succeeded t f 156
    run anthropic interpretation succeeded t f 3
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
    job code succeeded 156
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
    last_audit coding.round_done 2026-12-02T15:25:47Z 22631
    account amir human t owner t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account platform-operator human t  
    account ramtin human t owner t
    account review-agent agent t reviewer t
    account review-agent-neuro agent t reviewer t
    account review-agent-ortho agent t reviewer t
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
    current_context_by_version none 138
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
    studio_codinground 156
    studio_codinganswer 21
    studio_codedecision 20
    studio_exportartifact 15
    jobs_code succeeded 156
    runs_coding coding_checker succeeded 156
    runs_coding coding_reader succeeded 156
    interpreter_holds_standing 0
    categories 3
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    workspace gastroenterology Gastroenterology present
    workspace neurosurgery Neurosurgery present
    workspace orthopedic-surgery Orthopedic_Surgery present
    member amir gastroenterology Gastroenterology owner t
    member demo-reviewer gastroenterology Gastroenterology reviewer t
    member kasra gastroenterology Gastroenterology owner t
    member owner gastroenterology Gastroenterology owner t
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    password_hashes_digest 34c90021ddc343e041aef92c87869258eed215fefdf467b064a552783c6fd1f5
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 7
    audit_event answers.recorded 19
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event coding.round_done 156
    audit_event coding.round_queued 156
    audit_event context.changed 17
    audit_event decision.recorded 83
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 226
    audit_event export.created 15
    audit_event member.password_changed 2
    audit_event operator.member_added 3
    audit_event operator.password_reset 2
    audit_event operator.viewed 134
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 288
    audit_event provider.finished 563
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 563
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    sessions 4
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 643
    r1_table studio_accessrecordrepeat 18
    r1_table studio_securityevent 29
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 74
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 4
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 137
    encounters_round_state_outside_eight 0
    jobs_code_active 0
    table_rows studio_encounter 226
    table_rows studio_providerrun 599
    table_rows studio_codinground 156
    table_rows studio_accessrecord 643
    table_bytes studio_encounter 286720
    table_bytes studio_providerrun 16703488
    table_bytes studio_codinground 2097152
    table_bytes studio_accessrecord 819200
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-02T19:07:38Z
    last_maintenance_weekly 2026-12-02T19:04:38Z
    web_db_connections 4
    web_db_connection_ages 1165,1074,922,649
    table_rows studio_codinganswer 21
    table_rows studio_user 12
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
    r4_table studio_billingaccount absent
    r4_table studio_billabledocument absent
    r4_table studio_ledgerentry absent
    r4_table studio_monthlybill absent
    r4_table studio_fundsrequest absent
    index studio_funds_request_account absent
    index studio_ledger_account_bill absent
    index studio_ledger_account_time absent
    r4_indexes 0
    r4_indexes_invalid 0
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z` (cpt-studio-db's id, image and start: `docker inspect cpt-studio-db --format
'{{.Id}} {{.Image}} {{.State.StartedAt}}'`, read with the baseline; pre_app_r4.sh holds it before app - a restart since
this declaration, a host reset's, is a stop there, judged first - and post_check_r4.sh after the act - no restart,
recreation or re-imaging - and a swap restore's `docker update` changes none of the three: package review round 3,
PKG-r3-0-2).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:10120c4399f6; converter
  replaces release 3.2's converter (its image f1510e4bb15b) with the revision's image (or keeps one already running it):
  release 3.2's converter is
  stopped (80 s) and removed before the new one is started and waited for (60 x 2 s). A refusal before the stop leaves
  release 3.2's running; a failure from the stop on (the new one not healthy in time, or its start failing) leaves no
  healthy converter, and every Word round of release 3.2's serving worker fails as busy until converter runs again -
  act_r4.sh's rerun with RERUN_DECISION_FILE after a newer preflight, at once, inside the window (RUNBOOK-r4.md 11.2);
  a run whose end is unknown is decided by hand (release 3's rule: package review of 2026-11-30, safety-0; package
  review of 2026-12-02, round 2, PKG-r2-2-1).
- pre_app_r4.sh (not a phase): read-only; PRE-APP PASS, pending exactly studio.0029_r4_billing, the serving pair release
  3.2's (its web on 127.0.0.1:9151), quillmd-cpt the declared STAGE_9151 and both declared
  stages the revision's own renders, the database container the declared one, no test copy (cptg-*) running.
- app: migrate applies 0029 alone (one attempt expected: migrate_bounded runs it again only after a lock timeout, at most four attempts in all, and the post-check prints a note naming any retry for the act's report); the web switched 9151 to 9150 blue/green (S1 to S6), the worker replaced
  (S4); every container started with `CPT_STUDIO_BILLING=off` and `CPT_STUDIO_DOCUMENT_PRICE_CENTS=800` (the web and the
  worker), release 3.2's four feature settings unchanged (ICD10 checker), no CPT_STUDIO_CMS_FACTS; app's clinical counts
  equal the reading it ran on; its receipt names release 3.2's pair as the one it replaced.
- passages, license-note: as release 3 (no row changes beyond their receipts).
- verify: read-only; the serving pair's billing reported (one mode, one price).
- billing-grant: none (billing off: act_r4.sh refuses it, R4-26 (3)).
- The live check: no upload (billing off); its reads write only the read records, sign-in rows and rate windows any
  member's reads make (rows the comparison sets aside).

**Database deltas against the baseline:**

    studio_migrations 28 29
    studio_migration_last 0028_r3_run_lookups 0029_r4_billing
    r4_table studio_billabledocument absent 0
    r4_table studio_ledgerentry absent 0
    r4_table studio_monthlybill absent 0
    r4_table studio_fundsrequest absent 0
    index studio_funds_request_account absent valid:studio_fundsrequest
    index studio_ledger_account_bill absent valid:studio_ledgerentry
    index studio_ledger_account_time absent valid:studio_ledgerentry
    r4_indexes 0 23
    r4_ledger_reversals <missing> 0
    r4_accounts_with_rows <missing> 0

The rows set aside are the comparison's (baseline_compare_r4.py's, release 3's word for word) and, in the post-check
alone, r4_table studio_billingaccount: with billing on, a member's first read of the session makes the practice's
account (lane BS's session_block), so ordinary use moves it; it is judged instead - exactly 0 with billing off, as
here (nothing reads or makes an account while billing is off). The numbers: billing off writes no billable document,
ledger row, bill, funds request or account, so each release-4 table is 0 after app and no billing row of a kind is
read; R4_INDEXES_AFTER is measured on the rehearsal's database after its forward (PLACEHOLDERS.md). Nothing is
subtracted: with billing off the live check uploads nothing (WALK_ENCOUNTER unset), and no document may be made since
the reading app ran on. audit_events moves by its declared parts alone - none here.

**Clinical counts:** identical - app's counted encounters, encounters coded, jobs by kind and state, runs by purpose and
state, unknown outcomes, sends in flight, standing holds and the four tables of the coding build equal the reading app ran
on (read after app by post_check_r4.sh, against the reading app ran on; at the declared baseline: encounters 226, coded 137); after the act, every clinical row equals
that reading (billing off: the live check uploads nothing).

## After the install: the live check (ordinary use, not a phase)

`python3 -I /home/claude/cpt-r4-20261130/release/live_check_r4.py --tree <act checkout>/cpt-studio --revision
10120c4399f64029656106fc668859cb72cb3e20 --customer-credentials <the walk agent's credentials document> --encounter 6c450473-ceb7-4f06-8660-d5794a3cb777
--billing off --scan-evidence <the scan's folder>/scan-evidence.json --out <a new evidence folder>`, after
`ops/scan_customer.py --base-url
https://cpt.quillmd.com --credentials <the walk agent's credentials document> --out <a new folder>` (GET only, opening no
document: never --all or --encounter, D361, D409; its result pass, begun at most two hours before the live check, which
holds its evidence to this install's own passing scan of live) - no walk upload with billing off (ops/walk.cjs's paid
walk belongs to the later act that switches billing on): the new look with no billing surface, release 3.2's build
header (release 3's version) answered 409, /ops/billing answering 404 to a member. Then post_check_r4.sh, no sooner
than ten minutes after S1 and after S4. Evidence by path only, never a document's text.

## The access log, the hour before against the hour after

access_report_r4.sh act once S3 + 1 h has passed: any 5xx of release 4's web in its first hour to a request but
/health/ is STOP AND JUDGE (9.8, the lead's R3P-1, D-R2-55); release 4's routes print as their templates.

## Then: the owner's own look (class c): not asked at this install (D458)

Class (c): not asked, D458.

## Must not change

Every clinical row (billing off: no walk upload); the accounts, memberships, workspaces, password hashes and operator
grants; release 3's ICD-10-CM releases and codes (r3_table rows) and its FoundAnswer tables, release 3.2's four feature
settings (ICD10 checker) and its CMS reference sources (dormant: no import); the database container and its limits
(memory.swap.max 0 and memory.max 536870912: RUNBOOK-r4.md's swap step); /etc/cpt-studio/ (no file written: no payment
credentials, D478; the coder's key copy the owner's, rotated at release 3.2's install - no key change here); the
co-tenants' answers (scripts/check-cotenants.sh) and app.quillmd.com; every other nginx vhost; deploy/ (byte-identical);
every image (nothing removed: release 3.2's cpt-studio:706f9221a313, the switch-back's, kept); the coding path
(studio/jobs.py and studio/fable/** byte-identical to release 3.2's, G3).

## Validation per phase

Each phase's receipt read before the next (receipt.py, phase.sh); verify ends ok with the serving pair's billing in one
mode; the live check's summary and post_check_r4.sh (exit 0 only when every part passes, two-directional); the access
report after S3 + 1 h.

## Rollback per phase, and its limits

Before app: nothing to undo but a converter that failed from release 3.2's converter's stop on, whose undo is its rerun
(the converter bullet above); a continuation under a new declaration runs image and converter again (converter with
RERUN_DECISION_FILE when its last run failed).

An app that does not end exit 0 (release 3's rule, kept: package review of 2026-12-02, round 2, PKG-r2-2-0): before the
switch (S1, S2) the installer's undo leaves release 3.2's pair serving and its worker running again; after it (S3, S4),
when the undo finishes, release 3.2's pair serves again - and the act ends, a new install a new declaration. An app that fails at S5 or after the swap - its new pair already serving - undoes nothing: release 4's pair serves on 9150, switch-back is refused (it needs an app receipt that ended ok), and app cannot run again under this declaration (pre_app_r4.sh would find no pending migration and the web on 9150); the receipt names what is left, and the way on or back is decided by hand and recorded in the act's report - what is left cleared as the receipt says and app run again under a new declaration, or this revision's rollback-app through the door, as below. In three
cases switch-back is refused (no successful app receipt, and no preflight passes while cpt-studio-web-next is left):
the undo does not finish; a close names a record (the receipt's "left": cpt-studio-web-next beside cpt-studio-web, the
old worker parked - ops/INSTALL.md's back or S4 keep layout); or the door's ceiling stopped app (act-r4-app.log ending
exit 124, or 137 when the undo outlived timeout's 15 s; no receipt, or one saying interrupted; killed inside S3, no
undo ran and quillmd-cpt may name 9150). The way back is then this revision's rollback-app, run by hand through the
door under this declaration (act_r4.sh refuses it), its decision in words in a 0600 file of release/reasons/:

`(cd /opt/meddoc-pro/.worktrees/cpt-r4-act-20261202 && RULED_ACT_MAX_SECS=9000 bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261202-cpt-studio-release-4-install.md -- python3 -B cpt-studio/ops/install.py --phase rollback-app --revision 10120c4399f64029656106fc668859cb72cb3e20 --receipts /home/claude/cpt-studio-install-20261023)`

Killed inside S3 with the vhost file naming 9150, STAGE_9151 (release 3.2's web's port) is put back through the root helper
and reloaded once, the
recovery's first step, before rollback-app (ops/INSTALL.md, Recovery notes; rollback-vhost is not for this); in the S4
keep layout, the records the close named are cleared on this revision's web first (ops/INSTALL.md, Reinstalling an
older revision). No worker is started by hand. Let nobody reload nginx before the recovery: a reload moves traffic to the port the file
names. Exit 124 or 137 from the door means the watchdog stopped the act, not that it failed: the database is judged row
by row against this declaration first (PLAN 6.5). 0029 stays applied. After any of these the act ends, and what is left
is cleared as the Recovery notes say, under a new declaration.

After a successful app: the incident path is `SWITCH_BACK_DECISION_FILE=<file> bash act_r4.sh switch-back` after a
fresh preflight, to release 3.2's pair in the modes its own app gave it (provider disabled, coding live, no --billing:
release 3.2's tree has no studio/billing.py: the installer refuses record or enforce for it, and act_r4.sh passes none), started with this installer's four
settings - release 3.2's own (ICD10 checker) - and the owner's key as release 3.2 runs it (no key change since). Its
limits (PLAN 6.6, D478's form; with billing off at this install no billable document, hold, ledger row or billing
audit row exists, so the billing ones bind only once billing has been switched on):

- release 3.2 serves beside the five tables and reads none of them; billing's rows stay as they are;
- billing's audit rows are release 3's own table, not one of the five: release 3.2's practice export (export_workspace
  in its image; record_bundle._audit_trail at 706f9221a, unchanged from release 3's) copies each row's data whole, so
  with enforce it would give
  the practice each billing act's Requested by (an operator's money acts; billing-grant's "Ruled act <reference>"), a
  credit limit's operator-only reason and, for an operator who holds a membership of the practice, the operator's
  name (R4-15, R4-19 5, D509 10: never; lane INT round 1's R5, beb43a6e8): no export-workspace runs while release 3.2
  serves;
- an upload made during a switch-back is never billable (release 3.2 writes no billable document) and never
  charged;
- a round of a billable document that finishes during a switch-back (a Retry release 3.2 codes) is settled when release 4
  serves again, by its worker's start sweep (lane BC's worker_start) or a maintenance tick: its charge, if it is the
  document's first finished review, is written then, after the switch-back;
- a hold made before the switch-back stays held until release 4 settles it (release 3.2 shows no money);
- release 4's close at the switch-back fails what release 4 queued (X4): those documents are settled not charged when
  release 4 returns;
- release 3.2's pair carries neither release 3.1's AMA line nor D481's fix (release 3.2 is release 3 with the accuracy
  fixes, and release 3.1 was never installed alone: D496 held its PR #1547): while it serves, no footer or sign-in page
  shows the AMA line and no PDF, record bundle or
  practice export made then carries it (D469 (e)), and a new user's forced first password change, once made, stays on
  the change page (D481's defect; its Back link goes on); both return when release 4 serves again, and the owner's
  told line says so (RUNBOOK-r4.md item 12; package review of 2026-12-02, round 2, PKG-r2-3-3).
(PLAN 6.6's third limit, an open hosted payment session, is gone with the payment company, D478.)

It refuses, starting and stopping nothing, while release 4 holds a coding run whose outcome is unknown and not reconciled
on an encounter touched since its pair (undo_hazards; a worker restarted mid-send records one, as do a timeout and a lost
connection): reconciled on the console first, one operator act - the owner's: their platform-operator account (password and
passkey) is the only standing operator grant and no manage command reconciles, so the lead cannot clear it; a switch-back
that meets one waits on their reconcile, told to them in one line, not asked (D458), and release 4 serves until then
(RUNBOOK-r4.md item 12). It refuses too without a healthy converter.

## Known limits (R4-26 (1): R4-22 to R4-25 HELD, not built, declared as built; and the integration's recorded limits that ship)

- R4-22 held: a closed practice's payment may be recorded up to what it owes as R4-20 (2) reads literally - its bills'
  owed amounts plus a balance below zero; a positive balance is not netted, so a closed practice can be paid more than
  it owes by that balance, and no act pays a closed practice's positive balance out (billing-spec O8).
- R4-23 held: a bonus, and the part of a refund beyond what its own bill still owes, sit in the balance; a bill is paid
  only by payments, so a monthly-bill practice can be paused for a bill while a bonus or refund it was given sits unused.
  R4-19's reversal is no remedy for a bonus: reversing it only takes it back out of the balance - the bill stays owed,
  uploads stay paused, and the practice reads "Bonus reversed: entered in error" - and a refund is never reversed;
  uploads reopen when the bill's payment is recorded (R4-4). The operator's remedy stands only where the money in the
  balance is a payment's (R4-23: reverse the copy in the balance, or reverse and record again; its preview and fifteen
  days).
- R4-24 held: G8 stays as written ("each refused ... with a reused nonce"), which the refund act does not meet: a
  refund is keyed by its charge (`refund:<charge>`), once, and its nonce is checked for its form only, keying no row.
  So a refund of an already-refunded charge, whatever its nonce, writes nothing and is answered "refunded" ("That
  document was already refunded."), and a refund form's nonce sent again naming another charged document (or a nonce
  another act keyed) is not refused: that document is refunded, once. No charge is refunded twice.
- R4-25 held: the Billing menu entry follows the page's session as loaded: when billing goes off while a page is open,
  the entry stays until a reload (its view then answers 404).
- The integration's recorded limits that ship (laneINT/build/limits.md and each laneINT/rN/REPAIR.md section 7, every
  item re-read against the merge commit; each in one line with its record and the lead's word - accepted, or held beside
  R4-22 to R4-25 on the owner's pending list, D513): the build's L1, a reversal's pause day is date arithmetic (from 00:00 UTC of the reversal's date plus 15 days): accepted; L2, a reversed payment's funds request reads "No payment recorded for it yet" beside the payment and its reversal: accepted, its wording for a later round; L3, the console's "Bonuses and refunds this month (UTC)" is net of bonus reversals and can read below zero: accepted; L4, one nonce at once on two practices answered 500 on the payment, bonus and credit-limit forms: fixed, round 1's record (R6: closed); L5, no raced test of a whole-practice destruction beside a closed practice's act (the lock analysis and the SQL-capture pin stand): accepted; L6, a refund after the close can leave a closed practice a positive balance no act pays out (BL O8): held beside R4-22; L7, 0029 was changed in place before any install (kept test databases start fresh; live has never run it): accepted; L8, the reversal's preview is drawn outside the account's lock (the act does what is true then, the exact inverse): accepted; L9, a reversal's rows carry none of the payment's way, reference, day or request (read from the reversed row): accepted; L10, the reverse link drops the page's cursor: accepted; L11, CI's release4_pins names S0's scaffold alone (the billing modules run in the script's whole test run): accepted; L12, the walk and the preview mock exercise no reversal (the rehearsal does): accepted; L13, the rulings' readings (a fresh nonce, the whole amount, never on a hold, a charge after the close, two reversals of one bill, J1's unpaid_bill): accepted as the lead's readings; round 1's R1 and round 2's L7 and round 3's 5, the property test does not reach a part payment reversed on or past its pause day, a refilled refund, or the two-bill order (unit tests pin each): accepted; round 1's R2 (round 2's L5), a bill keeps listing a document whose refund money a reversal took back ("1 document, $8.00, paid $8.00"): accepted; round 1's R3, spent refund money taken back comes from the balance below zero (a pay-as-you-go practice is asked by its next bill, never paused for it): accepted; round 1's R4, one reversal row a part a place, one reversal an act (the lock and the reversed check): accepted; round 1's R5, release 3.2 serving after a switch-back would export billing events with their Requested by: declared as a switch-back limit (no practice export while release 3.2 serves); round 1's R6 and R7, records only (BUILD.md's claims restated; CONTRACT S0-1's wording said more than the API's 404, held by G1): accepted; round 2's L1, refund money spent beside another payment's (the same money net, a different bill): accepted; round 2's L2 and round 4's 4, a debt put back on the bill the reversed payment paid rather than a later month's (the same total; the form shows it before the act): accepted; round 2's L3, round 3's 2 and round 4's 1, another payment's money in the balance (displacement; the spending order's trade): held beside R4-23 (R4-26), pinned at a7ac6aca7; round 2's L4, a bonus spent after the check repaid credit (credit in use again, no pause for a pay-as-you-go practice): accepted; round 2's L6, _repaid under a mocked clock (tests only): accepted; round 3's 1, one check a bill, both returned newer first (the same total, an earlier bill owes): accepted; round 3's 3 and 6, the act's own part in the balance spent by a document ends in credit (the same total): accepted; round 4's 2, 3 and 5, order-dependent outcomes of several reversals (seeds 3 and 44; unequal checks), the same total: accepted, R4-23's held build the cure. Each is dormant at this install (billing off: no billable document, ledger row or bill is written) and is judged again by the act that switches billing on.

## What is not claimed

- No real money: every practice is synthetic (D425), payments are recorded by an operator (D478), and no card, key or
  checkout exists. A payment company is a later release, the owner's choice.
- Billing accuracy beyond the suite, the integration's refutation rounds (wf_e4c1a953-79c's four rounds over the integration branch: 27, 8, 13 and 8 verified findings, each repaired with failing-first tests, mutation proofs and the full suite (laneINT/r1/ to r4/REPAIR.md); the last round five medium and three low) and the rehearsal: billing
  is off on live, so nothing on live exercises it at this install (the later act that switches it on walks it).
- No browser reads the Billing view on live at this install (billing off; the walk's is the later act's). No step loads
  a console page signed in
  (the live check, the walk, verify and the post-check reach the console only signed out or as a member; the
  rehearsal has no operator browser): its pages over live's records and its acts are the suite's, and a 5xx of one in
  release 4's first hour is seen only if someone opens it then (the access report). With billing off no browser renders
  the customer pages on live and nothing on live reads the AMA line (the later act's walk reads the customer page's
  footer line, ama.page; nothing reads the console's or the sign-in pages').
- The rehearsal's coder is disabled (no route out): its rounds end by hand, and its operator acts run through lane BC's
  writers, not the console's POSTs (REHEARSAL notes in RUNBOOK-r4.md).

## ePHI security evaluation (register A28)

Unchanged in kind from release 3 and 3.2: synthetic-only site (D425); billing's tables store amounts, ids, dates and fixed keys,
and three fields an operator types (LedgerEntry's note and reference, which the practice reads, and requested_by, which
billing's audit events repeat; the forms ask for no patient details, and nothing enforces it), and no title: the
practice's own ledger page and its download read a document's title through the document as they are drawn; the
console's billing pages name no document title (the content gate stands); no new outbound connection (no payment
company); no new secret.

## Stop conditions

A placeholder left; a rehearsal not passed whole (REHEARSAL_RESULT: before this commit, RUNBOOK-r4.md item 2); a script
of the package not the one "The package as run" names (act_r4.sh refuses a changing phase, exit 9, and records the
difference, NOT-AS-DECLARED, in a read-only phase's or a switch-back's log, as release 3 did: package review of
2026-12-02, round 2, PKG-r2-0-2);
BASELINE DIFFERS or a PRE-APP STOP (the serving pair not the one this act replaces, and a test copy - cptg-*, uid 10150 -
running, among them; a SWAP RESET - the database's swap limit back at max, nothing else moved - is restored under its own
ruled act and read again: RUNBOOK-r4.md's swap step; quillmd-cpt not the declared STAGE_9151, the declared stages
not the revision's own renders, or the two stages not one digest each, different; the database container not the
declared one - its id, image and start); the installer's
preflight refusing a uid 10150 task outside CPT
Studio (the test copies taken down, then a preflight again under a new TAG: RUNBOOK-r4.md item 10); a declared billing mode
other than enforce or off, or a payment mode other than none, or billing lines that disagree; a revision whose installer
names `--payment-mode`; any phase not ending ok (a converter that failed from release 3.2's converter's stop on is rerun
first, as its bullet says); the door's ceiling reached (a phase's log ending exit 124 or 137: the database judged row by
row first, PLAN 6.5); any non-200 sample in app's availability record (S1 to the end of S5), judged and recorded before
passages (RUNBOOK-r4.md 11.5: release 3's stop, kept); the post-check's non-zero exit (UNEXPECTED rows, a document made
since the reading app ran on - billing off: the live check uploads none -, a payment setting or CPT_STUDIO_CMS_FACTS in
a container, the billing settings not the declared ones, release 3.2's image gone, the database container not as
declared); any 5xx in release 4's
first hour (STOP AND JUDGE); a web or worker killed for memory or restarted in its first ten minutes (a switch-back).

- **The gates on the merge commit** (RUNBOOK-r4.md item 1; release 3's stops, kept: its package review of 2026-11-30,
  round 2, truth-0; package review of 2026-12-02, round 2, PKG-r2-3-1): the final full suite without its last run
  passing whole (SUITE_RESULT); the walk's browser tests with `# pass` other than `# tests` or under the CI script's
  browser floor, or any failed, skipped, todo or cancelled (BROWSER_GATE); the merge commit's runs not all success in
  both views (CI_CITATION); deploy/, or studio/jobs.py and studio/fable/**, not byte-identical to release 3.2's revision
  (DEPLOY_DIFF_EXIT or CODING_PATH_DIFF_EXIT not 0): this declaration is not committed.
- **Preflight BLOCK (the health check)**, or the installer's preflight refusing (release 3's stop, kept: release 2's and
  3's words; package review of 2026-12-02, round 2, PKG-r2-0-0, PKG-r2-2-2). Every run of the health check from this
  declaration's commit to the act's report is report-only: none of its auto-fixes is run (no restart of a QuillMD
  container, no build-cache prune). A QuillMD container it reads unhealthy, or a host it reads 502, 503 or 504, is a
  stop, decided by hand - admin.quillmd.com among them, which since the admin move is CPT Studio's own web through
  quillmd-cpt, never QuillMD's Caddy; a yellow flag alone (disk, memory, load, swap) is not.
- **The owner holding back or objecting** (RUNBOOK-r4.md item 5; release 3's stop, kept: release 2's rulings Q2 and
  R3P-2): a hold of the AMA line (R4-21 (5): one constant of the revision with no setting, so a hold needs a revision
  without it, and this install waits for that revision) or an objection to a told item or the hour, before this commit:
  the act does not start under this declaration, their words recorded. Their replies before the commit, verbatim with their
  times, read as neither an acceptance nor a refusal: none; no acceptance by the owner is on record (the session transcript read at 2026-12-02T21:43Z: no message from the owner since the told message at 20:41:58Z). A hold or an objection that comes once the act
  has started stops it before the next phase up to app, their words recorded; one that comes once app has started does
  not undo app: passages, license-note and verify run as written, and it opens an incident in which the lead decides
  switch-back before the live check, recorded in the act's report.
- **The window's end** (Wednesday 2026-12-02 21:30Z to Thursday 2026-12-03 01:00Z (Wednesday 2 December 13:30 to 17:00 Pacific, PST), told to them): no changing phase up to app starts after it, a WAIT included; the act
  then ends under this declaration, and a new declaration names another hour, told to them in a one-line message of its
  own, the last of its turn; switch-back and rollback-app excepted. Once app has ended exit 0, the phases after it are
  completed whatever the hour.
