# Prospective declaration: CPT Studio release 4.6 (24edd02775c0 to c5ff09f6387e), the page warnings in plain words, an account refusal held and named, the common upload formats and 8 documents coded at once - and the Ophthalmology (eyes) category with its practice - blue/green over release 4.5 with the site kept online: no migration, one package added to the image (pillow-heif), one practice provisioned (eyes) with the two login credentials the owner ordered (D1120, D1121: the eyes owner's first password root-only, the agent's credentials file 0600) - no API key, no money, no deletion -, no nginx change, billing off, Dictation as release 4.5 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261219-cpt-studio-release-4-6-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). The lead commits it - never the package's preparation. Every upper-case name in
double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read); act_r46.sh refuses the committed
declaration while one is left. The binding lines below - the revision, the pair this act replaces, the act checkout in
parentheses, the package as run, the feature, coding-figure, worker-memory, billing and payment lines (no approval line: billing is
off), the three Dictation lines (and NO access line: release 4.6 runs no access act), the stages, the Baseline block,
the database container's line below it and the deltas table (the eyes category's provisioning rows alone: release 4.6
declares none) - are read by act_r46.sh, pre_app_r46.sh, baseline_diff_r46.sh, post_check_r46.sh and live_check_r46.py in
exactly these forms.
Written from release 4.5's committed declaration (docs/foundation/mutations/20261217-cpt-studio-release-4-5-install.md)
and the coder-key rotation's (docs/foundation/mutations/20261217-cpt-studio-coder-key-rotation.md); the draft's own
consistency is held by tests/t_decl_r46.py and tests/t_docs_r46.py. The package was derived at release 4.6's branch head
c528635b242b and extended in place for the eyes category at its provisional candidate M0 = d8d7d94292c9 (the eyes branch
with release 4.6's head merged in, D1134); repoint_r46.py moves it to the eyes PR's merge commit on main, from which the
revision's two placeholders are filled (PLACEHOLDERS.md). -->

Authority: the lead's D1070 to D1078 (release 4.6's plan and its split: plain-word page warnings, an account refusal held
and named, the common upload formats, documents at once), D1086 (8 documents at once, from the funded organization's own
rate-limit headers) and D1089 (pillow-heif 1.9.0), release 4.6's rulings recorded before any code
(docs/foundation/rulings/2026-12-18-cpt-studio-release-4-6.md: R46-0, R46-6, R46-7, R46-F, R46-C), D1036-D1049 (release
4.5 installed and live), D1062-D1069 (the coder key rotated to the owner's funded account by its own ruled act, release
4.5's web moved to 9150 on the same image) and D458 (no questions: decide, do, record; money, keys and deletion of data
stay the owner's); and for the eyes category the owner's D1120 ("it should relase into 4.6 release") and D1121 ("start the
eye"), recorded in docs/foundation/rulings/2026-10-23-cpt-studio-gi.md (its newest section: Ophthalmology (eyes), slug
ophthalmology-eyes, logins owner-eyes and review-agent-eyes, installed in the same act under one declaration) and
RULINGS.md's 2026-12-18 eyes row, its build and its one refutation read in D1127 and its paid test in D1129-D1130 (E1 and
E2, $3.22). Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door,
`scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.5's installed revision to the revision)

`24edd02775c02c43e18213b54cd3c2068e6f3718..c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b`: 103 files changed, 11084 insertions(+), 685 deletions(-) - 95 under cpt-studio/ and 8 under docs/ (git diff --shortstat with the credential classes excluded, the same figure with none excluded; the mechanism controlled: one exclusion more, of **/*.md, reads 90 files - read at this fill); first-parent merges #1584 (c5ff09f63, feat/cpt-eyes-20261218, the Ophthalmology (eyes) category: 46 files changed, 2850 insertions(+), 85 deletions(-), 44 under cpt-studio/ and 2 under docs/), #1583 (f70250d93, feat/cpt-r46-quote-check-20261218, release 4.6's four changes: 61 files changed, 6975 insertions(+), 601 deletions(-), 59 under cpt-studio/ and 2 under docs/), #1582 (f638499c7, docs/cpt-coder-key-rotation-20261217: 2 files changed, 107 insertions(+)), #1581 (e0dd99f8a, docs/cpt-r45-act-report-20261217: 1 file changed, 331 insertions(+)) and #1580 (6f729d185, docs/cpt-r45-declaration-20261217: 2 files changed, 822 insertions(+)); release_r46.json re-derived at the revision by repoint_r46.py --final (REPOINT-RECORD-20261219T115148Z.md, every check ok; release_r46.json sha256 188e9c795144969e): no migration pending (studio 0032_codinground_page_facts, dictation 0007_choose_mode); requirements.txt and requirements.in adding pillow-heif==1.9.0 alone, requirements-dev unchanged; the Dockerfile and deploy/ byte for byte release 4.5's; the installer moving INSTALLED_FIGURES, SPECIALTY_NAMES, WORKER_LIMITS and coding_figures (8 documents at once, 4 before; the worker's memory cap); app.js and bulk.js moved, the client build customer-2026-12-16 unchanged; one new run purpose, count_refused, and one new hold reason, account; no new model, table, state, job kind, audit event or template; the eyes category adding the specialty ophthalmology-eyes alone - written from DELTAS-r46.md and `git diff --shortstat 24edd02775c0... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.5 named (DIFF_MERGES: the docs merges #1580, #1581 and #1582 -
release 4.5's declaration and the swap-limit restore's, its act report, the coder-key rotation's declaration and report -
outside cpt-studio/, the door and the co-tenant check, so nothing of them is built or installed by this act -, and
release 4.6's own PR, feat/cpt-r46-quote-check-20261218: ONE declaration for its four changes); the deploy diff none
(deploy/ and the Dockerfile unchanged since release 4.5); NO migration (studio stays at 0032_codinground_page_facts,
dictation at 0007_choose_mode: release_r46.json migrations.pending []); requirements.txt and requirements.in each add ONE
package, `pillow-heif==1.9.0` (R46-F, the lead's D1089: HEIC and HEIF photos, read in the converter's bounded child),
requirements-dev.txt unchanged; the installer release 4.5's but for its documents coded at once (INSTALLED_FIGURES: 8,
given to every container it starts - R46-C, the lead's D1086) and, from release 4.6's repair round 2, the worker's memory
cap (WORKER_LIMITS, raised, its swap equal - the lead's D1097: read from the merged branch at the repoint, the worker
memory lines below); the client build unchanged (`customer-2026-12-16`: no
page is told to reload); app.js and bulk.js moved (the plain page words, the new formats' names), styles.css,
Dictation's two and bulk.css not; no route, setting, job kind, audit kind or state added - one run purpose added,
`count_refused` (the run a token count the account refused leaves: never sent, costing nothing), and one hold reason,
`account` (R46-7); the worker's stage kinds unchanged (`code, date`). And the eyes category's PR (feat/cpt-eyes-20261218,
merged after release 4.6's - one declaration for both, D1120): the installer's SPECIALTY_NAMES, settings.SPECIALTY_SLUGS,
provision.SPECIALTIES and the specialty check's SUBJECTS each gaining `ophthalmology-eyes` - `Ophthalmology (eyes)`, its
subject text the work D1120 names (release_r46.json eyes: each file release 4.5's otherwise, docstrings aside) - 23
synthetic eye documents and their manifest, tests and documents; no migration, no route, no setting, no static file;
the coder's request unchanged, the specialty check's request carrying the sixth specialty's line.

Revision to install: `c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b`, the merge commit on main of the eyes branch (feat/cpt-eyes-20261218, at the
final head e02cd738ffc55b9397d215838674bcb1b136a866, release 4.6's branch feat/cpt-r46-quote-check-20261218 merged into it and into main before
it - its tree the final head's on the install paths: REPOINT-r46.md). Release 4.5's installed revision, the pair this act
replaces: `24edd02775c02c43e18213b54cd3c2068e6f3718` (installed 2026-12-17, D1036-D1049: image cpt-studio:24edd02775c0 =
sha256:1b7dd6f3d916aac7d2a316ecd9e7eec420c18acd11d767b3c2b636c3f07d3352, its web on 127.0.0.1:9150 behind STAGE_9150
since the coder-key rotation's same-revision re-run, 9151 -> 9150 on the same image, D1062-D1069; read before app by
pre_app_r46.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r46-act-20261219), every phase through /home/claude/cpt-r46-20261218/release/act_r46.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261219-cpt-studio-release-4-6-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r46.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r46.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r46.sh its
own four, a difference a bound stop): act_r46.sh c48f4e6ba2b14f54, pre_app_r46.sh 56206681fa796cd3, post_check_r46.sh
180a508178809f44, baseline_r46.sh 0089013f5c3ad21e, baseline_compare_r46.py 323526bc2c75361a,
baseline_diff_r46.sh f61aabccd2ef666d, live_check_r46.py e92b835a896c1a15, access_report_r46.sh 40c5c4101ff44bca,
and the reads made around the act, held_check_r46.sh 76a2f38bb580fdd2, main_diff_r46.sh 009926718817bcc7 and
switchback_read_r46.sh 9f49ae0ac749f7b7; release 4.5's baseline_r45.sh 2c972a0bc146e0a0, unchanged, run by
baseline_r46.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r46.sh and post_check_r46.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r46.md
item 6): it stands in no binding paragraph of release 4.6 and is never hashed by this package.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on`.
(The revision's installer's six literals, release 4.5's: release_r46.json six_settings; AUTO_ANSWER off, so no D-F-45 line.
No setting, environment name or installer argument switches the plain page words, the account hold or the new formats.)

Coding figures before: `CPT_STUDIO_CONCURRENT_DOCUMENTS=4 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
Coding figures at install: `CPT_STUDIO_CONCURRENT_DOCUMENTS=8 CPT_STUDIO_DOCUMENT_CEILING_USD=25`.
(R46-C, the lead's D1086: release 4.5's installer gave its pair its settings' defaults, 4 documents at once and 25 US
dollars a document; the revision's installer gives every container it starts - the web, the worker, each one-shot, and a
switch-back's earlier pair alike - its own INSTALLED_FIGURES, 8 documents at once, the settings' default staying 4 for a
worker no installer started. Read from release_r46.json coding_figures - each revision's own coding_figures run on its
own settings - and held: pre_app_r46.sh to the running web's and worker's environment before app, post_check_r46.sh to
app's receipt's coding.figures and both containers after it. Why 8: the funded organization's limits, read from a paid
response's own rate-limit headers - 500,000 input and 100,000 output tokens a minute and 4,000 requests - leave room for
8 sends at once at about 6,000 output tokens a minute each, under half of either; a ramp-limit refusal still fails its
round busy for a human retry. The converter's wait grows with it: fable/document.py's converter_wait_seconds is
CONVERT_SECONDS for each of the worker's CONCURRENT_DOCUMENTS threads.)

Worker memory before: `memory=1610612736 memory_swap=1610612736`.
Worker memory at install: `memory=2684354560 memory_swap=2684354560`.
(The lead's D1097: release 4.6's repair round 2 raises the worker container's memory cap - WORKER_LIMITS' memory in the
revision's installer, its swap equal: hardening gives --memory-swap the memory, so no swap. It was DECIDED and not on the
branch when this package was first derived - c528635b242b's WORKER_LIMITS was release 4.5's, 1536m, 256 pids and a 1g
/tmp; repair round 2 raised it, and the provisional candidate M0 carries the raise (release_r46.json worker_limits:
memory_moved true) - so the line at install is READ, never typed: the repoint's --final derivation reads WORKER_LIMITS from the merged branch's
ops/install.py into release_r46.json worker_limits, and the line is filled from its words.candidate, the bytes docker
reports as the worker's HostConfig.Memory and MemorySwap (PLACEHOLDERS.md). The line before is release 4.5's installer's
WORKER_LIMITS (1536m, swap equal: release_r46.json worker_limits.words.live), as its act and the coder-key rotation's
re-run started the worker. Held: pre_app_r46.sh the running worker to the line before app, post_check_r46.sh the worker
app starts to the line at install, decl_precheck_r46.sh both lines to release_r46.json. Only the memory moves - the
worker's pids and /tmp, and every limit of the web, are release 4.5's (derive_release_r46.py refuses any other move);
the image phase's conversion gate converts its Word file under the same limits, and a switch-back's earlier pair,
started by this installer, runs the same cap.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 to 4.5 and by the coder-key rotation's app, unchanged here: app's line
names both modes live again, so the restarted pair keeps Dictation as it is. No "Dictation access at install:" line -
release 4.2's act switched the five practices on, D768, and release 4.6 runs no access act; act_r46.sh and
post_check_r46.sh refuse such a line. Live holds six workspaces - two of bariatrics-weight-loss, the sixth with no
Dictation switch row, so Dictation is off for it: the owner's to ask for, unchanged here. The eyes practice's workspace,
the seventh, made by this act's provisioning, has no switch row either: Dictation is off for it too.)

The stages: STAGE_9151
`994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.5's, 994705fe8e61... and 5939fd71656a..., deploy/ unchanged since
release 4.5; quillmd-cpt holds STAGE_9150 before app, written by the coder-key rotation's same-revision app at its S3,
D1062-D1069; app's S3 writes STAGE_9151).

## The phases, in order (act_r46.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.5's on 9150).
2. `image` - the revision's image `cpt-studio:c5ff09f6387e`, built as the installer builds it, on baseline_diff_r46.sh's
   BASELINE PASS at most 900 s old. Its requirements.txt adds pillow-heif 1.9.0, so its requirements (pip) layer is
   BUILT ANEW at this phase - pip install against PyPI, WITH the network, no earlier layer serving it (BuildKit's COPY
   cache key is the file's bytes and mode, and no build of this requirements.txt from the installer's own 0644 context
   precedes the act; the rehearsal's own build extracts its context under umask 077, 0600, so it never warms the act's).
   About 16 s for that layer: the rehearsal's r1 build, its PIP_LAYER_SECONDS line reading 'built'.
3. `converter` - the revision's converter (sealed, no network), replacing release 4.5's - it converts the new formats
   (R46-F: an old Word, RTF or OpenDocument text file as a Word file is converted; a photo or scan made into PDF pages in
   a bounded child, upright, under a size and pixel ceiling).
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r46.sh, not a phase - PRE-APP PASS: NO migration pending; the serving pair's coding figures the line before)
   then `app` - `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode
   live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live
   --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (applies
   nothing), the blue/green switch 9150 -> 9151, the new pair given 8 documents at once and its worker the revision's
   memory cap (the worker memory lines), the stored states recomputed
   (none expected to change).
6. `verify` - read-only, holding app's availability gate.
7. `provision-ophthalmology-eyes` (`BY=<the person who runs it>`: two words or more, each capitalised) - the eyes
   category's practice (the owner's D1120): the installer's provision phase with `--specialty ophthalmology-eyes
   --owner-username owner-eyes --agent-username review-agent-eyes --by <BY>`, after app and the newest verify newer than it
   ended exit 0, never after a switch-back, under the declaration app ran under, once, only while /health/ answers ok
   with the revision's release digest, and - any run, the first or a second - only while neither eyes account exists:
   act_r46.sh reads one read-only count of their studio_user rows in the database container first (0 goes on; 1 or 2 is
   refused with exit 8, the receipts and the database read and decided by hand; a count that cannot be read with 9),
   because the revision's provision command keeps an account that exists and writes an account.provisioned row
   recording nothing.
No secrets, cert, https-vhost, access act, reference data or billing-grant phase; no provisioning but the eyes category's.

## What the owner and members see after the install

In CPT Studio, every practice, with no switch:
- the page warnings in plain words (R46-6): a picture page is "a scan or photo of a page", drawn text "its words are an
  image"; "matched to the file" is said only of what the coding service cited or could not cite, never of a reading of a
  page image; every action ("compare ... before approving") is kept, and the document viewer shows the server's own page
  warning for a page it cannot search; a document coded before the page checks reads "This document was coded before CPT
  Studio looked at pages for scans and hidden text. Compare the quotes with the document before approving.";
- an account refusal shown as what it is (R46-7): a token count the account refused - by the API's status and type, its
  documented spend-limit codes, or a free control count with no document in it refused as well - holds coding for every
  practice and tells the member plainly that coding is paused for the account, never that the service is busy; an
  operator releases the hold, with a note, on admin.quillmd.com before anything is sent again; a document's own refusal
  never holds anything;
- the common upload formats (R46-F): beside PDF, Word (.docx) and text, an old Word file (.doc), RTF and OpenDocument text
  (.odt), and photos and scans - JPEG, PNG, HEIC/HEIF, TIFF (every page) and WebP - each accepted only when its own bytes
  agree with its name's suffix, its original kept exactly as uploaded (stored under a bare name release 4.5 reads too:
  R46-SEC-1), made into PDF pages before coding; a picture page reaches the page check as a picture, so its warnings
  stand (release 4.7's check reads them); the bulk upload still takes PDF files only;
- 8 documents coded at once instead of 4 (R46-C).
- a new practice, Ophthalmology (eyes) (the owner's D1120: one category for all eye care, optometry included), with its
  owner, owner-eyes - who must choose a password at the first sign-in, within 72 hours of the provisioning phase
  (STAFF_PASSWORD_UNUSED_SECONDS: after that the written password is refused like a wrong one, and an operator's reset
  gives a new one and a new 72 hours) - and its review agent, review-agent-eyes; their credentials written by the
  installer, the owner's to /etc/cpt-studio/initial-credentials-ophthalmology-eyes.json (root's), the agent's to
  ~/.cpt-studio/agent-credentials-ophthalmology-eyes.json (this user's, 0600), never printed. Fable codes eye documents as
  it codes the others, with no engine (D358, D568); release 3's features reach it through the installed scope `all`;
  Dictation is not switched on for it (no access act: its switch row none);
- the specialty check names the sixth specialty: every practice's specialty-check request changes by that one line at
  install, so a check read made under release 4.5 is never reused, and a round requeued mid-check at the install - and
  likewise at a switch-back - pays BOTH check reads again, a few cents (D1127's note) - a document of the eyes kind
  uploaded to another practice can now be named as Ophthalmology (eyes) when it stops;
- in the eyes practice, the live check's two synthetic documents (below), no member's.
No code, unit, modifier or quote a coder writes is changed by anything here: every existing coder and page-check request
is byte-identical (release_r46.json coding_path: the coder's adapter version and the page check's version unchanged);
the specialty check's request changes by the sixth specialty's one line alone (above). Dictation Studio is
unchanged. No page is told to reload: the client build is release 4.5's.

## Cost and time

- At install: no paid send by the act (the provisioning sends nothing). After the post-check, the live check's two
  uploads into the eyes practice are paid sends, a few cents each (document A: the specialty check's reads, stopped
  before coding; document B: the check's reads and one coding round) - approved practice since release 4.1's D672.
- After install, on the owner's funded Anthropic account (D1062-D1069), billing off: the plain words, the formats and the
  hold send nothing new; a document of a new format is coded as a PDF of its pages - the same request as any PDF of that
  many pages; a count the account refuses costs nothing and sends nothing; a control count is free. 8 documents at once
  spends no more a document - it spends sooner. The paid evidence, each claim held to its ledger by kind, is
  PAID-CHECKS.md's (the release-candidate paid tests, carried to the revision: PAID_CHECKS_RESULT).
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  its ACT_MINUTES line: r1's build time WITH its pip layer built anew (pillow-heif: PIP_LAYER_SECONDS, 'built'), plus the
  converter, the pre-app reads, app and verify; never the rehearsal's warm rebuild).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 17 of 19 exited 0; checks: 1785 of 1789 passed; summary sha256 d00e68c367055eaa` - the whole runner at the revision, nothing beside it: tests/run_tests.sh c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b /opt/meddoc-pro/.worktrees/cpt-eyes-20261218, 2026-12-19T18:50:40Z (its work folder's stamp) to 18:57:32Z (/home/claude/cpt-r46-20261218/release/scratch/test-work-20261219T185040Z/summary.txt, sha256 d00e68c367055eaaa26158e0773a97731685f418d9303c04ea21a9719b96e346; its console /home/claude/cpt-r46-20261218/build/tests-package-whole-20261219T185040Z.out, sha256 139d82fc93d41c1d, ending in that summary line; run_tests.sh exit 1): every test exit 0 and every check passed but the two repoint tests - tests/t_repoint_r46.py 20 of 22 and tests/t_repoint_apply_r46.py 15 of 17 - whose four failing checks are expectations made stale when the eyes extension moved M0 to d8d7d9429 (D1136), none a defect of the tool: two "M0's parent" ok lines repoint_r46.py deliberately no longer prints (M0_PARENTS = (): release 4.6's M0 is a commit of the branch); at least 70 tests or documents among the paths moved since M0 (release 4.5's calibration) where the eyes M0 gives 95 paths, 35 of them; candidate_of's words "the page warnings at <the stand-in>" where derive_release_r46.py writes the eyes-era words; and the nested whole run on the moved copy skipped for that - none of the four files changed by the repair of 2026-12-19 (each sha256 equal to its BEFORE list), the repoint itself applied and verified at 11:51Z (REPOINT-RECORD-20261219T115148Z.md, every check ok) and never run by the act: a recorded known limit, not repaired (the lead's D1117 rule 3; D1139 point 6), so RUNBOOK-r46.md item 1's "every test exit 0" is not met and is said here; the repair of 2026-12-19 (R1-R4) in its working copy, whose files the package now holds byte for byte (copy_in.sh at 18:49:56Z): 17 of 17 tests exit 0, 1,750 of 1,750 checks (the repoint tests not run there: git writes); the mutation proofs at this package state: the builder's batch in that working copy - every mutant whose target or killing test the repair moved, the 8 new among them - controls 11 of 11, 111 of 111 killed, each restored sha256-equal (16:41:53Z to 18:29:50Z: build/repair-1219/mutants-20261219T164153Z/summary.txt, sha256 1a03593d8d24bb3e), and in the package after the copy the 13 D-* and Z-PHASEPROV - controls 5 of 5, 14 of 14 killed, each restored sha256-equal, every package file unchanged by the run (19:01:36Z: scratch/mutants-20261219T190136Z/summary.txt, sha256 d739c859cf649906); the 23 rehearsal mutants (23 of 23 killed in the package at 15:38Z: scratch/mutants-20261219T153836Z, sha256 3f30a88941f6b4b0) and the 19 P-* (killed in the package's 13:44Z batch, 159 of 159: scratch/mutants-20261219T134452Z, sha256 8d40bdb742ec50be) standing on those runs, their targets, tests and inputs unchanged but baseline_compare's tied-line order, which cannot rescue a mutant that changes a row's value; the 15 R-* unprovable until the two repoint tests are aligned (D1139 point 7)
- CANDIDATE_TREE: main_diff_r46.sh /opt/meddoc-pro/.worktrees/cpt-eyes-20261218 c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b at 2026-12-19T15:57:49Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r46-20261218/release/act/main-diff-r46-20261219T155749Z.console, sha256 c743c0f01374826d; main_diff_r46.sh 009926718817bcc7, its sha256 list row) - an identity by design: the candidate - act_r46.sh's CANDIDATE, release_r46.json's candidate and derive_r46.py's HEAD - is since repoint_r46.py's move (REPOINT-RECORD-20261219T115148Z.md) the revision itself, whose tree e2f79ee77ee8c97faee617a239a23c77cadc7907 is the final head e02cd738f's and M0 d8d7d9429's (git rev-parse at this fill); a tree compared with itself proves nothing, so what proves the package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r46.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - the full suite at d8d7d94292c9ed57c0bd16527e800ee9dba05c26 (M0, the eyes branch with release 4.6's head merged in), whose tree e2f79ee77ee8c97faee617a239a23c77cadc7907 is the revision's and the final head e02cd738f's (git rev-parse at this fill), so no test file differs and none is re-run: release 4.6's m_suite46.sh harness copied whole to /home/claude/cpt-eyes-20261218/suite and re-pointed by a counted script (D1134), one run under suite slot 2, the worktree's changes 0 at its start and its end (with ignored files 0), 2026-12-19T07:08:23Z to 11:47:54Z, rc 0 (/home/claude/cpt-eyes-20261218/suite/logs/suite.summary, sha256 58480fd674ccab15): 1 Django, 07:08:23Z to 07:38:15Z - 259 modules, 8 workers, fresh databases, each exit 0 (suite-django.summary, sha256 f32f881825d91036), its skips release 4.6's own (three dictation and document modules 1 each; test_r46_formats 2, the HEIC tests, for want of pillow-heif in the local venv - run in CI, which installs it: D1133, D1135); 4 ops serially as the CI script runs it - Ran 1504 tests, OK (skipped=2); 5 verification - Ran 56, OK; 6 node - app.test.cjs 323 of 323, billing.test.cjs 105 of 105, dictation.test.cjs 258 of 258, bulk.test.cjs 428 of 428, test_walk.cjs with Playwright 179 of 179 and as CI runs it 123 passed of 137 (14 skipped), each exit 0; 2 the browser modules one at a time with Playwright, 07:58:07Z to 11:41:49Z - 12 of 12 OK (BROWSER_GATE); 3 tests.test_web_process alone (suite-webprocess.summary, sha256 d1fb2e460d46763e); 7 the CI script's own checks, 11:43:09Z to 11:47:54Z - 20 PASS, 0 FAIL (ci-checks.summary, sha256 846b0fcb88e6f808; pip_audit: no known vulnerabilities found); and CI on PR #1584's head e02cd738f (cpt-studio 5,883 tests OK, skipped=20; ops 1,504; verification 56; pillow-heif installed: D1135) and on the merge commit (CI_CITATION); the lead's D1133, D1134 and D1135
- BROWSER_GATE: from the full suite at d8d7d94292c9 (SUITE_RESULT; the revision's tree e2f79ee77ee8), the run that made each: ops/test_walk.cjs with Playwright, ended 07:57:32Z, exit 0, `# tests 179 # pass 179 # fail 0 # cancelled 0 # skipped 0 # todo 0` (/home/claude/cpt-eyes-20261218/suite/logs/suite-node-test_walk.cjs.log, sha256 37dd6dbe3076b2e4; as CI runs it, without Playwright, 123 passed of 137 with 14 skipped - CI's runners skip every browser test: suite-node-test_walk-ci.cjs.log, sha256 17f4f776ca3422e3); the Chromium modules one at a time with Playwright in the suite's browser phase (suite-browser.summary, sha256 c8e1c62f0bf74d20), twelve OK, each exit 0, 07:58:07Z to 11:41:49Z: tests.test_lists (Ran 64), test_session_news (5), test_dictation_walk (3), test_dictation_page_browser (33, 8237.953 s), test_ax_browser, test_bulk_layout_browser, test_d820_browser, test_empty_box_browser, test_hold_browser, test_redraw_browser, test_room_browser and test_stall_browser (1 each) - none crashed by a transient, so none was re-run alone for one; every OK line one this run made
- CI_CITATION: read 2026-12-19T13:58Z by full SHA (c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b; gh run view, headSha checked) and by branch main (gh run list --branch main), both views the same three runs, each completed/success on that SHA - the lead's read (/home/claude/cpt-r46-20261218/build/ci-citation/ci-citation-c5ff09f6.txt, sha256 ccc6c917505440d8; D1138): CI (push) run 50483697861 (2026-12-19T11:49:15Z to 12:13:54Z); secrets-scan (push) run 50483697858 (11:49:15Z to 11:49:49Z); cpt-studio (push) run 50483697880 (11:49:15Z to 13:58:24Z); PR #1584's runs on its head e02cd738f green at 10:26:42Z and main's on f70250d9 3 of 3 before it merged (D1135); merged by bash scripts/merge-pr.sh 1584 at 11:49:12Z (D1135)
- REHEARSAL_RESULT: PASS - `rehearsal_r46.sh all` at the revision (REHEARSAL_DIR /home/claude/cpt-r46-20261218/rehearsal-1; the lead's run, D1138) after its selftest (15:50:53Z: dk 32 of 32 refused, 2 rehearsal shapes accepted, docker never called), 2026-12-19 15:51Z to 15:56:42Z, exit 0: REHEARSAL PASS - every GATE line of both logs a PASS, 71 GATE PASS in the harness log and 0 GATE FAIL; its steps live0 13, forward 22, provision 1, bulk 8, back 15 and again 12 gates passed, 0 failed; the provisioning step, the eyes category through the act's own table reader: the first run exit 0, {'owner-eyes': 'created', 'review-agent-eyes': 'created'}, account.provisioned, the audit rows and the security events but maintenance.* and dictation.sweep moved [2, 2, 0]; the second run exit 0, both kept, nothing made - refused by phase_provision's own rule, as R4 now refuses it before the door; the load lines m 14, s 94, b 113 and f 213, every sample 200; PIP_LAYER_SECONDS c5ff09f6387e: 16 built; IMAGE_BUILD_TIME c5ff09f6387e: docker build 21.8 s; ACT_MINUTES 2 (68 s: image 21.8 s, converter 20.7 s, pre-app reads 4.1 s, app 21.4 s, verify 0.5 s); the teardown at 15:57:06Z (containers and network cpt-r46-rh-* removed; the images cpt-r46-test:* kept, item 8's DRY_IMAGE among them); /home/claude/cpt-r46-20261218/rehearsal-1/RESULT.md (sha256 d297047b1cc60104, written by the lead from its two logs), logs/rehearsal.log sha256 56ab2f1f8cfe1d4f and harness/logs/rh.log sha256 99260100bb1c4d9f, each equal at this fill; the rehearsal reads at run time only baseline_r46.sh, switchback_read_r46.sh, release_r46.json and the older chain files, none of which the repair of 2026-12-19 (R1-R4) touched (D1138, D1139), so its verdict holds for the package as run
- PAID_CHECKS_RESULT: PASS at c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b by the lead's carry (D1132, D1136), no new payment - the release-candidate paid tests read from their ledgers by kind: release 4.6's eight probes of the new formats and the page words at c528635b242b9f85a897371f3d3aff13b3ecc4de (8 of 8 EXACT, every RC check PASS; 32 real sends, $5.606728), the tall pictures at c716db43e7334288ccf634807efecdc62133613b (4 of 4 EXACT, every RC check PASS; 16 real sends, $4.066368) and the eyes category at 210c604a440d1953623c6206d15629728adafdad (the specialty check: two agreeing reads 'ours' on all four; 3 of 4 EXACT, e1 DIFFERS on the shared section reader's false hold of H25.12, judged a PASS for the change by the lead, D1129-D1130; 16 real sends, $3.224984) - $12.898080 in all, on the funded account. Such a test cannot show: a real doctor's document (every document made up); live (test copies, never live's database, worker or files); the revision's own sends (carried by the lead's D1132 and D1136 - its pages and coder requests byte-identical, its specialty check's the eyes paid test's - never re-sent); a rate (each document sent once). (the release-candidate paid tests, carried to the revision by the lead's
  D1132 and D1136 - no new payment and no re-pinned run: the 4.6 probe copy's eight probes at c528635b, the
  tall-picture copy's four at c716db43 and the eyes copy's four at 210c604a4; PAID-CHECKS.md holds each claim to its
  ledger by kind)
- HELD_CHECK_RESULT: held_check_r46.sh 24edd02775c02c43e18213b54cd3c2068e6f3718 c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b at 2026-12-19T19:04:20Z, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/cpt-eyes-20261218, at the revision; held_check_r46.sh 76a2f38bb580fdd2, its sha256 list row; its output /home/claude/cpt-r46-20261218/release/act/held-check-20261219T190420Z.txt, sha256 bf67d73185f328ee, 52 lines; D1140), its last line `possibly held: 4`: first-parent merges #1584 #1583 #1582 #1581 #1580; 56 runtime files (56 under cpt-studio/); the positive control deploy-prod.sh named by 75 files; 47 declarations and reports naming a runtime file of the range - 6 reports and 37 declarations each with every named revision an ancestor of the running revision (release 4.5's own 7 of 7), and 4 READ IT lines, each judged by name and NOT HELD, for releases 4.3's and 4.4's reasons, which still hold: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page, another product's static file, its act done) and the cpt-studio database swap-limit restores of 2026-11-30, 2026-12-02 and 2026-12-05 (the database container's limits, no revision, each done) - this range's installer change touches neither (git diff 24edd027 c5ff09f6 -- cpt-studio/ops/install.py, +36/-13: no line naming QUILLMD_VHOST or db_cgroup, and the one naming swap a comment on the worker's own memory and swap kept equal, WORKER_LIMITS, D1097)
- MAIN_DIFF (reading 1): main_diff_r46.sh /opt/meddoc-pro/.worktrees/cpt-eyes-20261218 c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b origin/main --fetch at 2026-12-19T19:30:44Z (origin/main c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b - main is the revision itself), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r46-20261218/release/act/main-diff-r46-20261219T193044Z.console, sha256 61f3fe02b0471d33)
- OWNER_TOLD: 2026-12-19T19:04:56Z and 2026-12-19T19:22:30Z - two told messages, each one message and the last of its turn (its record's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r46.md item 5; D1139 point 9, D1141), the second moving the stay-off and the window earlier on the owner's own message (OWNER_REPLY) and keeping the first's other content (its words: "Everything else in my earlier message stays the same."), in session a46db068-ccc1-445c-a7ab-f621b647caa6's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/a46db068-ccc1-445c-a7ab-f621b647caa6.jsonl: the first, line 17189, at 2026-12-19T19:04:56.145Z, 3424 characters (3428 bytes as UTF-8), sha256 2c38aaf55859f8ba847c8a17addd3430ae93d0e592a7ef2dc936e011b5f362f7, its text kept byte for byte at /home/claude/cpt-r46-20261218/lead/OWNER-TOLD-20261219.md (what installs - the plain page words, the account hold, the new formats, 8 at once, coding unchanged, the Ophthalmology (eyes) practice with owner-eyes and its first password within 72 hours and review-agent-eyes, the sixth specialty's one line; the first window and stay-off; no reloads; the money with billing off, the paid tests' $12.90 and the live check's two made-up eye documents, A's "Don't code it" his to press and B to be left as it is; synthetic-only; no live Dictation test; the switch-back and its limits, EYES-SB-1 whole and EYES-SB-2; nothing needed from him, the two login credentials he ordered, no API key, money or deletion); the second, line 17830, at 2026-12-19T19:22:30.805Z, 638 characters (642 bytes as UTF-8), sha256 3ac78e4d936fb9f57b5abdb6468be8df2595b21458426c382ced51c942441479, its text kept byte for byte at /home/claude/cpt-r46-20261218/lead/OWNER-TOLD-2-20261219.md (the stay-off and the window moved earlier; the reason the act cannot start at once)
- OWNER_REPLY: 2026-12-19T19:20:53.948Z (line 17765): "if everythign is ready then run it if you dont have to wait unti l20 utc"

## Baseline (read-only, `2026-12-19T19:30:42Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r46.sh are binding)

baseline_r46.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r46.sh, baseline_diff_r46.sh and
post_check_r46.sh hold the declared baseline file to this block byte for byte). baseline_r46.sh judged its own swap limit
in this reading (db_cgroup memory.swap.max 0 and memory.max 536870912, exit 0: release 4.5's act report - its
before-told reading read max and nothing judged it):

    read_at 2026-12-19T19:30:42Z
    transaction_read_only on
    encounters 238
    revisions 239
    source_files 232
    contexts 106
    routing_runs 116
    provider_runs 657
    provider_runs_sent 621
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 3182
    reports 209
    jobs 842
    jobs_active 0
    users 19
    memberships 17
    workspaces 8
    login_attempts 254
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
    run_participant anthropic coding_checker succeeded 171
    run_participant anthropic coding_reader succeeded 171
    run_participant anthropic date_reader succeeded 1
    run_participant anthropic date_viewer succeeded 1
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic specialty_pages succeeded 11
    run_participant anthropic specialty_ref succeeded 4
    run_participant anthropic specialty_text succeeded 11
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
    encounter_state needs_review 8
    encounter_state no_codes 4
    encounter_state other_specialty 1
    encounter_state ready 123
    encounter_state ready_for_review 8
    encounter_state reviewed 35
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 171
    run anthropic coding_reader succeeded t f 171
    run anthropic date_reader succeeded t f 1
    run anthropic date_viewer succeeded t f 1
    run anthropic interpretation succeeded t f 3
    run anthropic specialty_pages succeeded t f 11
    run anthropic specialty_ref succeeded t f 4
    run anthropic specialty_text succeeded t f 11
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
    job code failed 17
    job code succeeded 171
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
    last_audit coding.round_done 2026-12-18T01:09:49Z 152453
    account amir human t owner t
    account ara human t reviewer t
    account brose human t reviewer t
    account demo-reviewer human t reviewer t
    account kasra human t owner t
    account ops-agent agent t  
    account owner human t owner t
    account owner-bariatrics human t owner t
    account owner-neuro human t owner t
    account owner-ortho human t owner t
    account owner-vein human t owner t
    account penayati human t reviewer t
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
    current_context_by_version none 150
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
    studio_codinground 188
    studio_codinganswer 29
    studio_codedecision 40
    studio_exportartifact 22
    jobs_code failed 17
    jobs_code succeeded 171
    runs_coding coding_checker succeeded 171
    runs_coding coding_reader succeeded 171
    interpreter_holds_standing 0
    categories 5
    category bariatrics-weight-loss fable-coding@1 present
    category gastroenterology gi-profiles@3 present
    category neurosurgery fable-coding@1 present
    category orthopedic-surgery fable-coding@1 present
    category vascular-surgery-vein fable-coding@1 present
    workspace bariatrics-weight-loss Bariatrics_(weight_loss) present
    workspace bariatrics-weight-loss West_Medical present
    workspace gastroenterology Gastroenterology present
    workspace gastroenterology Gastroenterology_Associates_of_Beverly_Hills present
    workspace neurosurgery Neurosurgery present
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
    member owner-neuro neurosurgery Neurosurgery owner t
    member owner-ortho orthopedic-surgery Orthopedic_Surgery owner t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner t
    member penayati gastroenterology Gastroenterology_Associates_of_Beverly_Hills reviewer t
    member ramtin gastroenterology Gastroenterology owner t
    member review-agent gastroenterology Gastroenterology reviewer t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer t
    member review-agent-neuro neurosurgery Neurosurgery reviewer t
    member review-agent-ortho orthopedic-surgery Orthopedic_Surgery reviewer t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer t
    password_hashes_digest cb4ae1e07c8976799a873c67c399ac84695ecf1bf52cebfd29483a211b17fb6a
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 11
    audit_event answers.recorded 23
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event bulk.date_queued 1
    audit_event bulk.file_sent 1
    audit_event coding.round_done 171
    audit_event coding.round_failed 17
    audit_event coding.round_queued 188
    audit_event context.changed 17
    audit_event decision.recorded 103
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 238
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
    audit_event provider.counting 358
    audit_event provider.finished 621
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 621
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 11
    audit_event specialty.code_it 4
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 1173
    r1_table studio_accessrecordrepeat 67
    r1_table studio_securityevent 34783
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 11
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 149
    encounters_round_state_outside_eight 1
    jobs_code_active 0
    table_rows studio_encounter 238
    table_rows studio_providerrun 657
    table_rows studio_codinground 188
    table_rows studio_accessrecord 1173
    table_bytes studio_encounter 303104
    table_bytes studio_providerrun 18866176
    table_bytes studio_codinground 2301952
    table_bytes studio_accessrecord 1523712
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-19T19:15:19Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 2805,1832,1346,738
    table_rows studio_codinganswer 29
    table_rows studio_user 19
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
    r41_column_set studio_codinground.specialty_check 15
    r41_password_others 75e7889da7f5a626c9d0b092880ad4afedca511074935c9685a80f01945f7b50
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
    r42_access gastroenterology none
    r42_access gastroenterology on
    r42_access neurosurgery on
    r42_access orthopedic-surgery on
    r42_access orthopedic-surgery none
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 34710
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
    r46_workspace 10b11fd4-3bd7-4db3-aeeb-2a9f177c2bde bariatrics-weight-loss
    r46_workspace 187a392d-29a7-4852-850d-16b61a2eba13 bariatrics-weight-loss
    r46_workspace 22d897fa-f6b7-4ebf-80ec-d33ba181b236 orthopedic-surgery
    r46_workspace 49680997-2a2e-450b-8140-5109105f95bc orthopedic-surgery
    r46_workspace a2ce9b87-5a80-46fa-89f7-8eb30b18e527 gastroenterology
    r46_workspace a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d vascular-surgery-vein
    r46_workspace ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8 gastroenterology
    r46_workspace c19e918c-e640-4a8d-b11a-c27723bc861d neurosurgery
    r46_password_others cb4ae1e07c8976799a873c67c399ac84695ecf1bf52cebfd29483a211b17fb6a
    r46_password_set owner-eyes absent
    r46_password_set review-agent-eyes absent
    r46_password_change owner-eyes absent
    r46_password_change review-agent-eyes absent
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-12-18T06:58:43.560974347Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r46.sh holds it before app
and post_check_r46.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:c5ff09f6387e (its pip
  layer anew, with the network); converter replaces release 4.5's converter with the revision's image.
- app: the migrate applies nothing - no row of the database moves (no table, column, content type, permission, index or
  beat row; the stored states recomputed, none changed; no export made); the containers web and worker replaced
  9150 -> 9151, each given CPT_STUDIO_CONCURRENT_DOCUMENTS=8 (release 4.5's pair ran 4) and CPT_STUDIO_DOCUMENT_CEILING_USD
  25 as before - the worker's documents at once 4 -> 8, and nothing else of either environment; the worker started with
  the revision's memory cap and swap (Worker memory before -> at install: the lead's D1097), every other limit of either
  container release 4.5's; quillmd-cpt's upstream to
  9151 (STAGE_9151); release 4.5's image kept.
- verify: read-only.
- provision-ophthalmology-eyes: the database rows of the table below and no other; no security event; files written:
  /etc/cpt-studio/initial-credentials-ophthalmology-eyes.json (the owner's, root-only, by the installer's root helper) and
  /home/claude/.cpt-studio/agent-credentials-ophthalmology-eyes.json (the agent's, 0600, this user's) - named by path and
  mode only, never opened - its receipt in /home/claude/cpt-studio-install-20261023 (provision-<stamp>.json: its accounts
  created, its two files by path, require_password_change true, reset_passwords false) beside the installer's own log
  of the one-shot (provision-<stamp>-NN-provision.log, its passwords redacted by the installer), and the act's log,
  act/act-r46-provision-ophthalmology-eyes.log.
- The live check, after the post-check: the GI agent's and the eyes agent's sign-in and sign-out rows and their reads,
  and the eyes practice's two uploads (documents A and B, their rounds and runs) - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

    categories 5 6
    workspaces 8 9
    users 19 21
    table_rows studio_user 19 21
    memberships 17 19
    audit_event account.provisioned 11 13
    category ophthalmology-eyes fable-coding@1 <missing> present
    workspace ophthalmology-eyes Ophthalmology_(eyes) <missing> present
    member owner-eyes ophthalmology-eyes Ophthalmology_(eyes) owner <missing> t
    member review-agent-eyes ophthalmology-eyes Ophthalmology_(eyes) reviewer <missing> t
    account owner-eyes human t owner <missing> t
    account review-agent-eyes agent t reviewer <missing> t
    r42_access ophthalmology-eyes <missing> none
    r46_password_set owner-eyes absent usable
    r46_password_set review-agent-eyes absent usable
    r46_password_change owner-eyes absent t
    r46_password_change review-agent-eyes absent f

These rows are the eyes category's provisioning and no other: one category, one workspace, two accounts, two
memberships, one account.provisioned audit event an account (studio/management/commands/provision.py writes audit rows
alone - no security event), the new workspace's switch row by category 'none' (no access act switches it on), and the two
accounts' password rows - the owner's usable and to be changed at the first sign-in, the agent's usable and not flagged
(B4 step 6). Each count's before is the Baseline block's own value and its after that value plus what provision makes (1
category, 1 workspace, 2 users, 2 memberships, 2 events); act_r46.sh reads this table against the Baseline block at every
phase and refuses any other, decl_precheck_r46.sh before the commit, and post_check_r46.sh after the act (its expected
deltas file is this table, item 10's awk). release 4.6 itself declares no row: it adds no migration.

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r46.py's list, which pre_app_r46.sh,
baseline_diff_r46.sh and post_check_r46.sh all carry - are not compared by number; besides them, post_check_r46.sh alone
sets aside the two digests the eyes accounts' random password hashes move by an amount nobody can declare -
password_hashes_digest (every account) and release 4.1's r41_password_others (every account but its four) - and judges
them by r46_password_others (every account but the two eyes accounts: compared exactly, so a member's password changed in
the window is a finding) and the two accounts' rows above; and a NEW workspace's switch row and category by its id
(r46_access, r46_workspace rows the reading app ran on holds no row of: the eyes workspace's id is made at the act, so
nobody can declare it), held workspace by workspace to the reading app ran on - exactly one workspace more, the eyes
category's, its switch row none; every other workspace's two rows compared exactly as well. Two more are post_check_r46.sh's
alone: r4_table studio_billingaccount (judged there: 0 with billing off) and dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r46.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r46.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r46.py
before app and post_check_r46.sh after it take it as a count that may only fall (a rise DIFFERS). Every other row of the
reading is unchanged - the studio migrations (32, 0032_codinground_page_facts last), release 4.2's dictation rows
(content types 17, permissions 68, the indexes as read), release 4.3's other five bulk rows, release 4.4's rows (its
column as its app left it, its choose_mode count and its 22 count rows), release 4.5's rows (its column
studio_codinground.page_facts jsonb/null/none as its app left it, the rounds holding a page check, the drafts in review
with a finished line check: each a count its use left, compared exactly) and every workspace's Dictation switch row,
workspace by workspace (r46_access: release 4.5's act report's finding) among them - and the clinical counts -
encounters, documents, rounds, runs, answers, decisions, exports, dictations - identical, and the members and accounts
but the eyes practice's two, each as the table above moves them.

## After the install: the live check (ordinary use, not a phase)

After post_check_r46.sh ends `post-check exit 0`: `live_check_r46.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.5's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk;
the review dialog's hidden page paragraph) and release 4.6's: /api/session with release 4.5's client header
(customer-2026-12-16, the revision's own: no page is told to reload) 200 and an older build's (customer-2026-12-09) 409
client_outdated; the shell naming the revision's hashed app.js and bulk.js (each moved) with styles.css, billing.js and
bulk.css, and the revision's hashed dictation.js and dictation.css read by their URLs - HEAD, signed out: no page the agent
may open names them (app.js e9b28f1a6a09, bulk.js c1a2cd1d86f9, styles.css f35d4c411dd3, dictation.js c89dd34a1e0a, dictation.css 44daf502d3e1 - release_r46.json static_hashes at the revision: app.js and bulk.js moved (release 4.5's b814309ebea6 and 7adaab867d6a), the other three release 4.5's) - each 200 and immutable; the served app.js carrying release 4.6's plain page
words - its CODED_BEFORE and the viewer's three sentences for a page it cannot search, each cut from the revision's own
app.js - and its upload name rule (UPLOAD_NAME) taking every suffix the revision's storage takes; and, signed in, the
shell's upload input carrying the revision's accept list (.pdf, .docx, .doc, .rtf, .odt, .txt, .jpg, .jpeg, .png, .heic,
.heif, .tif, .tiff, .webp). The live check opens no document and sends nothing new as the GI agent: no route was added,
and the GI agent sends no POST but its own sign-in and sign-out (release 4.3's design); the first upload of a new format, and the first
account hold, are a member's. No live Dictation walk is planned: no account the lead can sign in with on live may
dictate (release 4.4's act report; D689), and the paid end-to-end run of release 4.6's code is the release-candidate
paid test on a test copy (PAID_CHECKS_RESULT), never a real doctor's visit (AGENTS.md: production verification).

The eyes practice (D1120, D1121), in the same run, after the rows above - release 4.1's practice rows and stop document
(D672), for one practice: its review agent (`--eyes-credentials ~/.cpt-studio/agent-credentials-ophthalmology-eyes.json`,
the installer's own file, read by path and never printed; another account's file is refused before any request) signs in;
its session names its workspace and specialty, `Ophthalmology (eyes)`, the agent a reviewer, billing null; its Documents
list answers; then it uploads two synthetic documents, each under a neutral title and each only while the practice holds
what this run made before it: "Live check document A" (`--stop-document`, release 4.1's own stop document, a
gastroenterology note: /home/claude/cpt-studio-completion-20261106/gemini-migration/proof-d352/inputs/gi-01.txt, sha256
40167001199e762135490c30873b8e5010e8b96a0a429c81122a9a5e3701b147) - the specialty check must stop it before coding:
other_specialty, one round, no code row, its sentence naming Gastroenterology and "Nothing was coded or charged"; the
agent's "Don't code it" refused 409 with the practice-only sentence; it still reads stopped - and "Live check document B"
(`--walk-document`, the revision's shortest synthetic eye document with a clean expected result,
cpt-studio/ops/verification/documents/ey-05-fundus-photographs-choroidal-nevus-right-eye.txt, sha256
5efbaea0a12943dc1432c84b7d1c85d0ebe769af1d067b441b1db483ffab1a62: one expected code, 92250) - the check must pass it and the
coder code it: a coded state, one round, at least one code row; then /api/billing 404 and the sign-out. Both cost a little
real AI money (the check's reads of each, one coding round of B; billing off: nothing charged to any practice), approved
practice since D672. They are written after the post-check and judged by the live check alone. The answer for "Live check
document A" in the eyes practice is "Don't code it" (final, never charged) - the owner's to press, told in the install's
last line; document B waits in his queue as coded, to be left as it is (an answer to a question on it starts a new coding
round at our provider cost). Document A is uploaded only when every row before it passed (the package's repair of
2026-12-19, R2): an earlier failed row withholds it, nothing uploaded, so the live check can be run again once that row
is judged; once document A exists the live check is never run twice - a failure after an upload is judged by hand from
that run's own summary.json (its documents' ids and states). The post-check log it takes is the newest
post-check-r46-<stamp>.log in act/ (R3: a later-stamped one refuses it before any request).

The command: `DECL_FILE=<act>/<decl> python3 -I /home/claude/cpt-r46-20261218/release/live_check_r46.py --tree
<act>/cpt-studio --revision c5ff09f6387e0829ae40d61b6c7e1890d9d2eb5b --mode live --agent-credentials <the GI agent's flat file> --eyes-credentials
/home/claude/.cpt-studio/agent-credentials-ophthalmology-eyes.json --stop-document
/home/claude/cpt-studio-completion-20261106/gemini-migration/proof-d352/inputs/gi-01.txt --walk-document
<act>/cpt-studio/ops/verification/documents/ey-05-fundus-photographs-choroidal-nevus-right-eye.txt --post-check-log
<the passing log> --out <a new folder in act/>`.

## The access log, the hour before against the hour after

access_report_r46.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 4.5 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones and the eyes provisioning's declared rows; every other account's
password hash (r46_password_others), membership and workspace; the studio and dictation migrations; release
4.2's dictation tables, their rows and every workspace's switch row; release 4.3's bulk rows; release 4.4's and release
4.5's rows; the stored reports (no export made, no stored PDF made again at install); the speech key's copy and the
coder's copy (unread, unrotated: the coder's rotated by its own act of 2026-12-17); every variable of the web's and the
worker's environment but CPT_STUDIO_CONCURRENT_DOCUMENTS (4 -> 8); every limit of the web and the worker but the
worker's memory cap and swap (the worker memory lines); nginx's quillmd vhost and every co-tenant; the database
container; /etc/cpt-studio/ beyond the eyes owner's initial-credentials file the provisioning writes; release 4.5's
image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; PRE-APP PASS before app (no migration
pending, release 4.5's pair on 9150 with 4 documents at once and its worker the declared memory cap, release 4.5's rows
as its use left them, nothing of the eyes category); verify ok; provision-ophthalmology-eyes ok (its accounts created);
post-check exit 0 (no row moved but the set-aside ones and the eyes provisioning's declared rows, the coding figures 8
and 25 in the receipt and both containers,
the worker's memory cap and swap the declared ones,
every workspace's switch row as before and one workspace more, the eyes category's, its switch row none; the eyes
provisioning's rows exactly, every other account's hash unchanged; its receipt and the agent's file by path); live
check exit 0 (the eyes practice's rows, documents A and B among them); the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.5's pair serves throughout; the new converter speaks the converter's protocol -
  release 4.5's worker takes any CPT Studio converter that runs: install.py converter_problem with no revision).
- From app on: `act_r46.sh switch-back` to release 4.5's pair (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r46.sh
  and a recorded decision; quillmd-cpt back to STAGE_9150. Nothing of the database is undone - there is no migration.
  Its limits, told to the owner before the commit:
  1. release 4.5's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent;
     and it codes 8 documents at once (the installer gives every pair it starts its INSTALLED_FIGURES), its worker under
     the revision's memory cap (WORKER_LIMITS: every worker the installer starts);
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); release 4.5 runs the date stage, so a batch waiting for its date never refuses it;
  3. release 4.6's data, which release 4.5 reads otherwise - no wrong code in any case - listed by id by
     switchback_read_r46.sh: a document uploaded under release 4.6 in a new format (an old Word, RTF or OpenDocument
     file, a photo or scan) shows no in-page view under release 4.5 and a Retry of it fails "This kind of document cannot
     be coded." with nothing sent, its rounds, codes and decisions kept as made; its converted view is kept as stored,
     served by no page of release 4.5's; a run release 4.6 left for a count the account refused (count_refused) is named
     by its stored purpose in release 4.5's console; a STANDING hold release 4.6 set for the account still pauses every
     practice's coding under release 4.5 until an operator releases it with a note; the page words go back to release
     4.5's;
  4. a page of release 4.6 left open keeps its app.js (the client build is the same, so no reload is forced) until it is
     reloaded: it may offer an upload of a new format, which release 4.5's intake refuses as a kind it does not take;
  5. the eyes practice stays (nothing of the database is undone): release 4.5's code knows five specialties, so the
     eyes practice's documents are listed and coded as before (Fable codes every specialty, D358) and its sign-ins work,
     but EYES-SB-1 - a practice holding Ophthalmology (eyes) among its ADDED specialties reads without it AT ONCE under
     release 4.5, its label and its specialty check alike (release 4.5's added-specialty reading keeps only its own five
     subjects), so an eye document there is stopped as not the practice's until a person presses Code it; and a console
     change to that practice's added specialties under release 4.5 drops the eyes specialty, with no removal row - and
     EYES-SB-2 - the operator's encounter card names the slug 'ophthalmology-eyes' where the category's name stood
     (D1127, the one refutation's two switch-back limits); switchback_read_r46.sh lists the eyes workspaces, their
     documents and the practices holding it among their added specialties, by id, for the told line.
- An app that did not end exit 0: rollback-app by hand through the door, the database judged row by row first.

## Known limits

- The plain page words, the account hold and the new formats have no switch: every practice has them once release 4.6
  serves; 8 documents at once is the installer's own figure, for every pair it starts.
- A picture page's warnings stand until release 4.7's AI check of quotes on pages with no text layer (R46-0, D1071): a
  photo or scan uploaded under release 4.6 reads "Pages to check" for each picture page.
- The switch-back's limits above, read in release 4.5's code (customer.document_json, fable/document.py prepare,
  operator.py RUN_LABELS, the worker's InterpreterHold read) - never on the live host, and no release 4.6 data switched
  back on the test copy unless the rehearsal of record says so (REHEARSAL_RESULT).
- The paid figures are the three paid-test copies' (made-up documents, photos and eye notes); no real doctor's document
  was paid-checked.
- Release 4.5's own limits stand (its act report's Known limits and Deviations - the live check's signed-in rows
  unverified on its install among them).
- The eyes category (D1127): every practice's specialty-check request changes by one line at install, so a check read
  made under release 4.5 is not reused, and a round requeued mid-check at the install - and likewise at a switch-back -
  pays BOTH check reads again (a few cents), not read A alone; its overlap questions are unmeasured (the optic nerve and the orbit against Neurosurgery, an orbital fracture
  against Orthopedic Surgery, an eyelid lift by a plastic surgeon, retinal photographs in a primary-care note, the word
  'optometry' absent from its subject text) - none shown to give a wrong verdict; and the live check reads document B
  coded, never its codes (its accuracy is the eyes paid test's, D1129-D1130: E1 and E2, two documents each).
- The eyes owner's first sign-in must come within 72 hours of the provisioning phase's start (its receipt's started_at),
  else an operator's reset on the console gives a new password and a new 72 hours.

## What is not claimed

- That a real doctor's photo, scan or old Word file codes well: the paid evidence is the three paid-test copies' made-up
  files (documents, photos and eye notes); the first upload of a new format is a member's.
- That 8 documents at once never meets a rate limit: the funded organization's headers leave room, and a ramp-limit
  refusal still fails its round busy for a human retry, never sent again automatically.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, or the release-candidate paid tests until
  PAID_CHECKS_RESULT says so.
- That the eyes category codes a real doctor's eye document well: its paid evidence is the eyes copy's made-up documents
  (D1129-D1130) and the live check's one document B; the first real one is a member's.
- That the revision's own requests were ever sent: the paid tests ran at c528635b, c716db43 and 210c604a4 and are carried
  to the revision by the lead's D1132 and D1136, never re-sent.

## Stop conditions

Release 4.5's, in release 4.6's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act
under this declaration (After a PRE-APP STOP); an UNEXPECTED line or any exit but 0 in the post-check or the live check
keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the new web in its first hour but /health/ is STOP AND
JUDGE; an objection of the owner's to a told item stops the act before the next phase up to app (after app, the lead
decides the switch-back before the live check); a provisioning that did not end exit 0 stops the act after it - its
receipt read, a second run only on RERUN_DECISION_FILE, only of one proven failed and only while neither eyes account
exists (act_r46.sh counts them first, read-only, before ANY provisioning run, and refuses with 8 when one does - the
revision's provision command keeps an account that exists and writes an account.provisioned row recording nothing -
so the receipts and the database are read and it is decided by hand; this act never passes --reset-passwords), the
release itself judged apart from it;
MAIN_DIFF 1 stops before the commit or the merge; a baseline reading
that baseline_r46.sh itself judges SWAP RESET (its exit 5) is restored under its own ruled act before any number of it
is used.

## The window

STAY_OFF_FROM Saturday 19 December 2026, 19:30 UTC = Saturday 19 December 2026, 11:30 am Pacific (the second told message's own words, moved from the first's "Saturday 19 December 2026, 20:00 UTC = Saturday 19 December 2026, 12:00 pm Pacific" on the owner's message; until the owner is told the install finished; item 8's reading no sooner); WINDOW Saturday 19 December 2026, 20:30–23:30 UTC = Saturday 19 December 2026, 12:30–3:30 pm Pacific (PST) (the second told message's own words, moved from the first's "Saturday 19 December 2026, 21:00–23:30 UTC = Saturday 19 December 2026, 1:00–3:30 pm Pacific (PST)") (about 2 minutes, the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-18T19:15:18Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r46.sh's read-only reading, exit 0, read_at 2026-12-19T19:07:09Z - 2 min 13 s AFTER the first told message (19:04:56Z), not before it as PLACEHOLDERS.md asks: a deviation of order the lead records (D1140) - the windows were set without it and are judged against it here: /home/claude/cpt-r46-20261218/lead/baseline-before-told-20261219T190709Z.txt, lines 316 and 317, sha256 309ebfa461c4435c, its stderr file empty): the daily runs about 19:15Z, so today's falls before or about item 8's reading and the next after the window's end, and its rows are no stop either way (the comparison sets the maintenance's last times aside and holds r43_bulk_rate as a count that may only fall); the weekly ran Wednesday 2026-12-16 19:06Z and falls next on 2026-12-23 - neither falls in the WINDOW (20:30 to 23:30Z); the owner told at 2026-12-19T19:04:56Z and 2026-12-19T19:22:30Z - two told messages, each one message and the last of its turn (its record's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r46.md item 5; D1139 point 9, D1141), the second moving the stay-off and the window earlier on the owner's own message (OWNER_REPLY) and keeping the first's other content (its words: "Everything else in my earlier message stays the same."), in session a46db068-ccc1-445c-a7ab-f621b647caa6's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/a46db068-ccc1-445c-a7ab-f621b647caa6.jsonl: the first, line 17189, at 2026-12-19T19:04:56.145Z, 3424 characters (3428 bytes as UTF-8), sha256 2c38aaf55859f8ba847c8a17addd3430ae93d0e592a7ef2dc936e011b5f362f7, its text kept byte for byte at /home/claude/cpt-r46-20261218/lead/OWNER-TOLD-20261219.md (what installs - the plain page words, the account hold, the new formats, 8 at once, coding unchanged, the Ophthalmology (eyes) practice with owner-eyes and its first password within 72 hours and review-agent-eyes, the sixth specialty's one line; the first window and stay-off; no reloads; the money with billing off, the paid tests' $12.90 and the live check's two made-up eye documents, A's "Don't code it" his to press and B to be left as it is; synthetic-only; no live Dictation test; the switch-back and its limits, EYES-SB-1 whole and EYES-SB-2; nothing needed from him, the two login credentials he ordered, no API key, money or deletion); the second, line 17830, at 2026-12-19T19:22:30.805Z, 638 characters (642 bytes as UTF-8), sha256 3ac78e4d936fb9f57b5abdb6468be8df2595b21458426c382ced51c942441479, its text kept byte for byte at /home/claude/cpt-r46-20261218/lead/OWNER-TOLD-2-20261219.md (the stay-off and the window moved earlier; the reason the act cannot start at once); no changing phase up to app starts after the
window's end.
