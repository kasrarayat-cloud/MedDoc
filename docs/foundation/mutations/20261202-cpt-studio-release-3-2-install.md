# Prospective declaration: CPT Studio release 3.2 (04cce3303c02 to 706f9221a313), the accuracy fixes, installed blue/green with the site kept online: no migration, ICD10 on to checker, the coder's key rotated, the web switched from 9150 to 9151, nobody signed out

<!-- Drafted 2026-12-02 by release 3.2's package builder (a single helper of the lead's, D517: no multi-agent workflow)
from release 3's committed declaration (docs/foundation/mutations/20261130-cpt-studio-release-3-install.md, its structure
kept section by section, every release-3-only section - the paid program, the ICD-10-CM import, the auto-answer gates, the
D-X-93 window - dropped as release 3.2 does not run it) and the owner's D500 and D514 to D518
(/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md), read against F
d6a87b0cb7f924dcf48dc15172b27c3addc42212 (fix/cpt-r32-accuracy-final-20261202, worktree cpt-r32-final-20261202, read
only). Every value known only later is a placeholder - an upper-case name in double braces - each listed in
PLACEHOLDERS.md with who fills it and from what read; act_r32.sh refuses this file while one is left. Values read at F
are given as references and are re-read at the merge commit. "Release 3's rule" or "the lead's ruling ..." name release 3's
and release 2's package rulings, whose rules this package keeps. -->

HIPAA impact (2026-12-02): synthetic-only unchanged; no new data store, flow or vendor; the same coder (Anthropic) receives the same documents, its checker's request also given the official ICD-10-CM list's facts for the codes the first coder wrote (ICD10 checker: data from the public list, no patient detail added); the coder's API key replaced by the owner's new one (D518), handled by metadata only - no person or script reads it; the CMS reference facts stay off; one synthetic walk document is coded on live after the install.

CONTINUATION (release 2's ruling R2P-5; RUNBOOK-r32.md, After a PRE-APP STOP), committed 2026-12-02 ~14:14Z: this declaration continues release 3.2's act begun under its first version (merged 78a1073e, sha256 of the file at that commit in the act's logs). Under it preflight (after a first preflight refused 'uid 10150 already runs 26 task(s) outside CPT Studio' - the two test copies cptg-*-9940 and cptg-*-9942, taken down at 14:08Z, databases kept), key-copy (KEY-COPY REMOVED 2026-12-02T14:08:38Z, inode 986538), secrets (coding_credentials anthropic created, source present, key names [ANTHROPIC_API_KEY]), image (cpt-studio:706f9221a313, sha256:f1510e4bb15b...) and converter each ended exit 0. pre_app_r32.sh then stopped twice before app: at 14:09:54Z on the database's cgroup reading memory.swap.max max (a precondition: restored to 0 at 14:11:07Z by docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md, committed 61aa5a9fd before its act, no restart), and at 14:11:25Z on BASELINE DIFFERS - the first version's baseline had recorded that very max. Nothing else differs: this version's baseline (read 14:12:32Z) equals the first's but for db_cgroup memory.swap.max 0 and the rows that age by themselves; every other value, the key block included (the rotation's declared input), is the first version's. Under this version image and converter run again (the earlier logs kept), then preflight and pre_app under TAG continuation, then app; key-copy and secrets are not run again.

Authority: the owner's directions recorded verbatim in DECISIONS.md - D500 (all the accuracy fixes, at once), D514 (F frozen), D517 ("Fixes live, then cpt.quillmd.com": release 3.2 goes live first), D518 (a new API key: the coder's key rotated at this install), D458 (do what is needed, ask him no questions) - with the release's rulings D-R32-1 to D-R32-7 and the lead's D502 to D513 in the tracked archive (docs/foundation/rulings/2026-10-23-cpt-studio-gi.md and RULINGS.md rows: grep -n 'D-R32-\|D518' docs/foundation/RULINGS.md docs/foundation/rulings/*.md at the declaration's branch (main 706f9221a plus f2eb51c6c): D-R32-1 (8 head rows / 33 archive lines), D-R32-5 (6/20), D-R32-6 (4/15), D-R32-7 (2/8), D-R32-T1 (1/3), D-R32-T2 (3/7), D-R32-T3 (10/12), D-R32-8 and D-R32-9 (1/2 each, recorded in f2eb51c6c before this declaration), D518 (1/1): every ruling of the release in both paths). Class (c), the owner's own look: **not asked, D458**.

## What this act does

Release 3.2 is a code-only release: F, the merged accuracy fixes (D514: logic fixes 1, 5 and 6 - Fable's own hold signals
reach the line; the official ICD-10-CM list fails closed and the checker's valid code reaches the line; one dispute, one
hold; instruction fixes 2, 3 and 4 - ask instead of deciding, what belongs on the claim, diagnosis conventions - with
D507's link sentence and D511's two wording calls; the CMS reference facts, built and OFF; fix 7, the installer's ICD10
'checker'). It changes on live, and nothing else:

- the image: the web and the worker, by the installer's blue/green app (9150 to 9151), and the converter, by its own
  phase, on the revision's image cpt-studio:706f9221a313 (built by the image phase from the merge commit: its id is known only
  then - the image receipt names it, and post_check_r32.sh reads it there and holds the three containers to it);
  release 3's image `sha256:2aed78f1ad9d3d1518964e3ca6fd5cb0f11c3bfb725733c73c0ccc9dc6f60ea3` kept for the switch-back;
- the environment the app writes: ICD10 `on` to `checker` (fix 7; D502 (2): the owner's D500 supersedes D-F-4's hold until
  I9's report for this release, D-R32-7); AUTO_ANSWER stays `off`, ANSWER_EFFORT `high`, FEATURE_SPECIALTIES `all`;
  CPT_STUDIO_CMS_FACTS is not set - the installer gives no value, so cptstudio/settings.py's default `off` holds and the
  reference facts stay dormant (D506, D517);
- the coder's key (D518): the owner replaced /etc/cpt-studio-provider-sources/anthropic.env himself, before this
  declaration's commit (root 0600 in the root 0700 directory; one line ANTHROPIC_API_KEY=...); the act removes the old copy
  /etc/cpt-studio/anthropic-credentials.env (key-copy, the root helper key_copy_r32.sh, through the door), `secrets`
  copies the new source unread (it refuses a copy that differs from its source rather than replace it), and `app`, with
  the same --coding-mode live, starts a worker whose mount holds the new copy (ops/INSTALL.md "Rotating the coder's key").
  Checked by METADATA ONLY, never by reading either file.

No migration: F's migrations are release 3's 28 (`git diff --name-status 04cce3303c025dc825cf7d06dbf56389241164dd d6a87b0cb7f924dcf48dc15172b27c3addc42212 -- cpt-studio/studio/migrations` prints nothing; 28 files at both; studio/models.py changes comments alone); at the merge commit: `git diff --name-status 04cce3303..706f9221a -- cpt-studio/studio/migrations` prints nothing; 28 migration files at 706f9221a (0001 to 0028). No icd10cm phase: release 3 installed the three lists, and F's ICD10CM_FILES are release 3's. No license-note phase. No vhost, cert, db or manage phase. Nobody is signed out.

Revision to install: `706f9221a31307a2a6e29f41cce1863a51a2a84f`, the merge commit of release 3.2's PR #1548 (fix/cpt-r32-accuracy-final-20261202 into main, through scripts/merge-pr.sh), its cpt-studio/ and scripts/ the frozen F's d6a87b0cb7f924dcf48dc15172b27c3addc42212 (exit 0 - `git diff --quiet a0e3a391682c54dd2f69a915187064b2e6c77ed2 706f9221a31307a2a6e29f41cce1863a51a2a84f -- cpt-studio scripts` (a0e3a3916 is F after the final refutation's repair, D519 and D523: d6a87b0cb..a0e3a3916 = e2e2bd6d3 rulings, 8c5232fcb, cf19947b1, 4eb7e20b7, a0e3a3916); the merge carries exactly the frozen code). Release 3's installed revision, the pair this act replaces: `04cce3303c025dc825cf7d06dbf56389241164dd` (image `sha256:2aed78f1ad9d3d1518964e3ca6fd5cb0f11c3bfb725733c73c0ccc9dc6f60ea3`, its install record docs/deploy-reports/20261130-cpt-studio-04cce330-release-3-install-and-live-check.md).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r32-act-20261202), every phase through
/home/claude/cpt-r32-20261201/release/act_r32.sh, which calls the ruled-act door - `bash scripts/run-ruled-mutation.sh
--declaration docs/foundation/mutations/20261202-cpt-studio-release-3-2-install.md -- python3 -B
cpt-studio/ops/install.py --phase <phase> --revision 706f9221a31307a2a6e29f41cce1863a51a2a84f --receipts /home/claude/cpt-studio-install-20261023
<the phase's fixed arguments>` for an installer phase, and `... -- bash /home/claude/cpt-r32-20261201/release/key_copy_r32.sh
remove <this declaration in the act checkout>` for key-copy - with the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in
act_r32.sh (release 3's: app's 2 x 3,600 s worker stops and its margin), every other RULED_ACT_* variable refused.

The package as run (sha256, first 16; act_r32.sh compares all ten at every phase, post_check_r32.sh its own six; a
difference a stop: release 2's review round 2 truth-8): act_r32.sh ccae755fc2b3eefc, key_copy_r32.sh
7e9070ee81d14125, pre_app_r32.sh b75b50c67416b25e, post_check_r32.sh 22dbc9cfcda4ef3c,
baseline_r32.sh 605403c8b1c255d2, baseline_compare_r32.py 726a31d691f6908e, baseline_diff_r32.sh
5e405a3aaae09bb5, live_check_r32.py 568c2455b7782cd7, walk_check_r32.sh 6a931d4dfde61236,
access_report_r32.sh ab2944e15f0ae652; release 3's baseline_r3.sh a95c983e48a9a210 (run by baseline_r32.sh only
at its full sha256, a95c983e48a9a21009d6302d35f0cee7026b685dbaafdf90fade364c4f320974, and running the four beneath it only at
theirs) and held_check_r3.sh a661460a23bff12f (the read made before this commit, unchanged); receipt.py and phase.sh, which
only print a receipt and carry REV, DECL and ACT (each checked again by act_r32.sh), are not bound.

Feature settings before (release 3): `CPT_STUDIO_ICD10=on CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all`.
Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all`.
D-F-45 confirmation: not needed: AUTO_ANSWER off, as release 3 installed it; nothing about the answer step changes at this install.
<!-- act_r32.sh refuses app unless the act checkout's ops/install.py binds the four, each once, to exactly the second
line's values, names no CPT_STUDIO_CMS_FACTS anywhere, and its FEATURE_SETTINGS_ENV is release 3's four keys alone;
post_check_r32.sh reads the same four from app's receipt and the running web's and worker's environment, requires the
two lines to differ in ICD10 alone (on to checker), and requires neither container to name CPT_STUDIO_CMS_FACTS. At F:
ICD10 = 'checker', AUTO_ANSWER = 'off', ANSWER_EFFORT = 'high', FEATURE_SPECIALTIES = ('all',) (install.py lines
261-264). -->

The stages, the revision's HTTPS template rendered as install.render does it for each web port: STAGE_9150
`3532f50c8f7420c415962195be7635748d97d4b9c423df5d8190ba7fe12e578d` and STAGE_9151 `57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19` (release 3's own two: cpt-studio/deploy is byte-identical between 04cce3303 and F, read 2026-12-02 with release 3's PACKAGE-NOTES.md R3-N9 command, its positive control release 3's values at 04cce3303; at the merge commit: 9150 3532f50c8f7420c415962195be7635748d97d4b9c423df5d8190ba7fe12e578d, 9151 57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19 (release 3's own STAGE_9150 and STAGE_9151)). Release 3's web serves 9150, so app switches to 9151 and writes STAGE_9151; a switch-back returns release 3's pair on 9150 through STAGE_9150.

The database container: `1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z` (docker inspect cpt-studio-db --format '{{.Id}} {{.Image}} {{.State.StartedAt}}', read with the baseline: nothing in this act restarts, recreates or re-images it).

**The deploy range against held declarations** (docs/DEPLOYMENT_RUNBOOK.md 2.5; `HELD_TREE=<a worktree holding both> bash /home/claude/cpt-r3-20261126/release/held_check_r3.sh 04cce3303c025dc825cf7d06dbf56389241164dd 706f9221a31307a2a6e29f41cce1863a51a2a84f`, release 3's script unchanged, a661460a23bff12f): exit 0, possibly held 4, each judged here: 20261129-quillmd-front-page.md (READ IT) and 20261129-quillmd-front-page-update-1.md (2 of 2 revisions not ancestors) - the QuillMD front page, another product's acts on front/ through the quillfront vhost, no runtime file of this act (cpt-studio/ only; front/ is outside the image); 20261130-cpt-studio-db-swap-restore.md (READ IT) - the database's swap limit restored on 2026-11-30, executed and complete; 20261130-cpt-studio-release-3-install.md (2 of 43 revisions not ancestors) - release 3's install, complete (D486), its two later names records of that act - none held by this act, none overtaken. A held declaration whose runtime files are in the range is judged jointly here or deferred by name here (overtaken, not overridden).

## Delta shipped (release 3's installed revision to the revision)

**This is a TREE, not one change** (AGENTS.md: "I deployed main" is not "I judged what I deployed"). The range 04cce3303c025dc825cf7d06dbf56389241164dd..706f9221a31307a2a6e29f41cce1863a51a2a84f: 53 files changed, 13,106 insertions(+), 522 deletions(-) - cpt-studio/ 28 and scripts/ 1 (the image and the CI script), front/ 16 (the QuillMD front page, outside the image) and docs/ 8 (records). Between 04cce3303 and main's 2b480faea5b0a0f5bf3c5188c988ad32f4b3e622 nothing under cpt-studio/ or scripts/ moved (23 files: 16 under front/, the QuillMD front page, outside the image, which install.py builds from cpt-studio/ alone; 7 documents). The full diff 2b480faea5b0a0f5bf3c5188c988ad32f4b3e622..706f9221a31307a2a6e29f41cce1863a51a2a84f, every file of it (D514's merge of the logic, instruction, reference-facts and fix-7 branches, D511's change, and whatever the final refutation and its merge add): 32 files changed, 7,882 insertions(+), 416 deletions(-), every file: cpt-studio/ARCHITECTURE.md (+47/-8); cpt-studio/cptstudio/settings.py (+11/-0); cpt-studio/ops/INSTALL.md (+13/-7); cpt-studio/ops/eval/acceptance-r32.json (+93/-0); cpt-studio/ops/install.py (+63/-6); cpt-studio/ops/test_install_cms_facts.py (+105/-0); cpt-studio/ops/test_install_release3.py (+24/-17); cpt-studio/studio/customer.py (+15/-3); cpt-studio/studio/fable/prompts.py (+130/-8); cpt-studio/studio/fable/result.py (+441/-19); cpt-studio/studio/features.py (+44/-10); cpt-studio/studio/jobs.py (+83/-11); cpt-studio/studio/management/commands/import_reference.py (+16/-8); cpt-studio/studio/models.py (+7/-3); cpt-studio/studio/reference/cms_facts.py (+380/-0); cpt-studio/studio/reference/importers.py (+342/-6); cpt-studio/tests/test_answer_step.py (+3/-1); cpt-studio/tests/test_cms_facts.py (+1272/-0); cpt-studio/tests/test_customer_r3.py (+65/-0); cpt-studio/tests/test_features.py (+3/-2); cpt-studio/tests/test_no_rule_engine.py (+18/-1); cpt-studio/tests/test_r1_repair_s.py (+23/-5); cpt-studio/tests/test_r3_answer_step_off.py (+6/-3); cpt-studio/tests/test_r3_dx_job.py (+584/-2); cpt-studio/tests/test_r3_dx_parity.py (+151/-4); cpt-studio/tests/test_r3_dx_prompts.py (+1074/-39); cpt-studio/tests/test_r3_dx_result.py (+1047/-2); cpt-studio/tests/test_r3_every_category.py (+16/-8); cpt-studio/tests/test_request_identity.py (+524/-242); docs/foundation/RULINGS.md (+23/-0); docs/foundation/rulings/2026-10-23-cpt-studio-gi.md (+1064/-0); scripts/ci/verify-cpt-studio.sh (+195/-1); first-parent log 2b480faea5b0..706f9221a: 706f9221a Merge pull request #1548 (the fixes). At F that diff is 31 files, 7,484 insertions and 409 deletions: cpt-studio/ARCHITECTURE.md, cptstudio/settings.py (CMS_FACTS, default off), ops/INSTALL.md, ops/eval/acceptance-r32.json, ops/install.py (ICD10 'checker'; CMS_FACTS_FILES, pins no phase imports), ops/test_install_cms_facts.py, ops/test_install_release3.py, studio/customer.py, studio/fable/prompts.py, studio/fable/result.py, studio/features.py, studio/jobs.py, studio/management/commands/import_reference.py, studio/models.py (comments alone), studio/reference/cms_facts.py, studio/reference/importers.py, twelve test modules, docs/foundation/RULINGS.md and rulings/2026-10-23-cpt-studio-gi.md, and scripts/ci/verify-cpt-studio.sh. None of studio/client_contract.py, studio/static/, deploy/, the migrations or studio/state.py moved: the page, its client version and its keys are release 3's, open release-3 pages carry on, and the stored list states derive as before.

## What the owner and members see after the install

**Told to the owner** (the owner chose this order (D517) and authorised the install and the run while he sleeps (2026-12-02 about 06:10Z, verbatim: "i probably goign sleep so whenever is the time run the tests and ill chekc resutls later"); told in chat at each step, never asked (D458), no cost told (D489); a reply is recorded verbatim with its time; class (c), his own look: not asked, D458; no cost telling, D489). In plain words, once the act has passed: the accuracy fixes are live on cpt.quillmd.com; ICD-10's check now also gives the second check the official list's facts for each diagnosis code (the "checker" setting your D500 approved; no paired comparison of with-and-without was made for this release); the audit agent stays off; the CMS reference facts are built but off; your new Anthropic key is in use (you placed it yourself; nobody read it), proven by one synthetic walk document coded on live; then your 120 documents run on your dashboard (D517).

**What changes for doctors:** documents coded after the switch get release 3.2's coding (fixes 1 to 7); documents coded before keep their rounds as they are, and a document coded again (Retry, answers) is coded by release 3.2. Nobody is signed out, and an open page carries on (the client version is release 3's). The coding pause at the switch: about 5 to 8 seconds with nothing coding (release 3's install measured 7.93 s against "about 5 seconds": its install record's notes).

**Cost:** the act sends nothing; the walk document is the install's one paid send - one coding of one short synthetic note, priced about as release 3's measured notes were (a short note $1.22 to $1.77, a realistic one about $0.75, ICD-10 on: release 3's declaration), the checker's longer request with the list's facts not measured (D-R32-7's residual), charged to the owner's new key (D518); its usage is in its two runs' rows, read into the act's report.

## Cost and time

The act's steps: preflight, key-copy and secrets (seconds), image (about 25 s at release 3), converter (about 10 s), the
preflight again and pre-app, app (about 3 minutes at release 3), passages and verify (about 15 s each): about
15 minutes from the first preflight to verify; the post-check no sooner than S1 + 600 s and S4 + 600 s;
the walk document a few minutes (release 3's short notes took 2 to 4 minutes to code); the access report at S3 + 1 h.
When: Wednesday 2026-12-02 from 14:30 UTC (06:30 Pacific, Wednesday), as soon as the declaration is merged (D460, D517), placed away from the daily and weekly maintenance due times, read with
`bash /home/claude/cpt-r32-20261201/release/baseline_r32.sh | grep -E '^last_maintenance_(daily|weekly) '`. Until app's S4 the
running release-3 worker still sends with the old key (its mount holds the file it was started with, ops/INSTALL.md); if
the owner has already revoked that key, a document coded before S4 fails its round and can be retried after it.

## Measured before this declaration

- F's freeze (D514; /home/claude/cpt-r32-20261201/final/FREEZE.md): from a git-archive export of F, Django 2,480 OK,
  identity 26, release3_pins 343, ops 1,278, verification 40, walk 81, the git-reading parts green in the worktree; the
  request pins measured twice, 0 moved. F's image as the test copy built it (D514's addendum):
  cpt-studio-test:d6a87b0cb7f9 = sha256:a3f20b37e57e6cf7a7cd54e09d09cf3d0afc81504396bff0cd8c6859427fcdee - a reference only:
  the live image phase builds its own image from the merge commit, and the post-check reads that image's id from the
  image receipt.
- The refutation (AGENTS.md's mandatory adversarial pass on the clinical generation path): logic two rounds,
  instructions three, reference facts two, the merge two, D511's change one (D514); the release's own final refutation of
  F's round-2 repair and its live-only risks, and the flaky test's fix: the final refutation of F's round-2 repair and its live-only risks (D519; one agent, lens and verifier, every finding reproduced on exports; /home/claude/cpt-r32-20261201/final-refute/): nothing new bites only on the live site; three low findings (F-r2-0-1's every-review half untested; F-r2-0-0's mixed shape; V7, a correction adopted on a line its round asks about), repaired with the flaky SignInRowsTests plan test (D523; /home/claude/cpt-r32-20261201/final/REPAIR-2.md; the rulings first, e2e2bd6d3); the replay of acc120's 169 rounds moves no line; the request pins moved 0 of 196.
- The final suite: F's final freeze stands for the merge commit (F_EQUALS_MERGE exit 0): /home/claude/cpt-r32-20261201/final/FREEZE-2.md, the full suite from a git-archive export of a0e3a3916 with the git-reading parts in its worktree - Django 2,486 OK (7 skipped), request identity 26 OK, release3_pins 349 OK, ops 1,278 (1,260 from the export, the 17 git-reading in the worktree), ops/verification 40 OK, walk 81 pass / 0 fail / 8 skipped; PR #1548's CI, cpt-studio and secrets-scan green on a0e3a391682c (F's freeze stands for the merge commit when exit 0 - `git diff --quiet a0e3a391682c54dd2f69a915187064b2e6c77ed2 706f9221a31307a2a6e29f41cce1863a51a2a84f -- cpt-studio scripts` (a0e3a3916 is F after the final refutation's repair, D519 and D523: d6a87b0cb..a0e3a3916 = e2e2bd6d3 rulings, 8c5232fcb, cf19947b1, 4eb7e20b7, a0e3a3916); the merge carries exactly the frozen code reads exit 0).
- Citations: on the revision 706f9221a31307a2a6e29f41cce1863a51a2a84f - CI 46883511440 success, cpt-studio 46883511360 success, secrets-scan 46883511356 success, each read by commit (the full sha) and by branch main at 2026-12-02T13:11Z, read by commit (the full sha) and by branch; this declaration's own
  merge commit's citation is read the same way before the act's first phase and recorded in the act's report (it cannot
  be named in the file it certifies).
- The rehearsal (D517's order): /home/claude/cpt-r32-20261201/rehearsal/REHEARSAL_RESULT.md (D521, D-R32-9; 2026-12-02 09:00-09:45Z, the test copy cptg-*-9942, synthetic only, coding replay): forward (cpt-studio-test:a0e3a391682c with live's settings ICD10 checker, AUTO_ANSWER off, CMS_FACTS off), back (release 3's cpt-studio-test:04cce3303c02 on the same database), forward again - health, sign-in, the list and every document's page and bundle 200 (the last forward's bundles 429 by the member limit, 10 per 10 minutes); the worker's Docker health on test copies reads unhealthy for both revisions (environmental); NOT rehearsed: the key's removal (key_copy_r32.sh acts on live's folders only; 95 checks on throwaway folders; its read at 09:35:33Z), the installer's phases (release 1-3's, unchanged but the ICD10 constant), a coded round.
- The release package's own tests (/home/claude/cpt-r32-20261201/release/TESTS.md): tests/run_all.sh on the package as committed, 2026-12-02 12:43:06-12:51:06Z: ALL TESTS PASSED (bash -n 10/10, python parse 14/14, t_key_copy 95, sim_act 95, t_pre_app 95, t_post_check 176, t_compare 81, t_set_aside 10, t_log_readers 83, t_live_check 89, t_walk_check 37, t_docs 44); with mutants 06:49-07:21Z: 24/24 applied and caught, 9/9 controls (TESTS.md); its review in four
  lenses (REVIEW.md): REVIEW.md: 22 findings, each fixed or recorded - high B-1 (a duplicated phases_rc in post_check_r32.sh let a failed passages or verify receipt end exit 0: removed, mutant C01) and SF-3 (the rehearsal's key step aimed at live's folders: the rehearsal runs the read only); medium B-2, T-1, T-2, S-2, SF-1, SF-2, SF-2b, O-3; low T-3, T-6, SF-4, O-1; info T-4, T-5, S-3, SF-5, SF-6, SF-7, O-2.
- The recorded walk document at the baseline: `bash /home/claude/cpt-r32-20261201/release/walk_check_r32.sh 6c450473-ceb7-4f06-8660-d5794a3cb777` -> walk_recorded gi-01; walk_encounter present; walk_workspace gastroenterology Gastroenterology; walk_agent_members review-agent; walk_created_by review-agent agent; walk_rank 13; the walk document (gi-01) is present, made by its practice's agent member review-agent (the practice's agent member(s): review-agent), and the live check's five pages of 50 reach it (13 newer); WALK DOCUMENT OK.

## Baseline (read-only, `2026-12-02T14:12:32Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r32.sh are binding)

Read with these commands, all read-only (SELECT and SHOW only, in a read-only transaction, through the database
container's own psql; docker inspect; counts, names, states and ages only, never a document, response, quote or
credential; the key by lstat alone, never a byte of either file):

`(umask 077; bash /home/claude/cpt-r32-20261201/release/baseline_r32.sh > /home/claude/cpt-r32-20261201/release/declared-baseline-20261202.txt)`;
`(cd <a worktree under /opt/meddoc-pro/.worktrees/> && bash scripts/check-cotenants.sh)`;
`docker ps -a --filter label=org.quillmd.cpt-studio=1 --format '{{.Names}} {{.Image}} {{.Status}} {{.Ports}}'`;
`docker image inspect cpt-studio:04cce3303c02 --format '{{.Id}} {{index .Config.Labels "org.opencontainers.image.revision"}}'`;
`docker inspect cpt-studio-db --format '{{.Id}} {{.Image}} {{.State.StartedAt}}'`;
`sha256sum /etc/nginx/sites-available/quillmd /etc/nginx/sites-available/quillmd-cpt; readlink /etc/nginx/sites-enabled/quillmd-cpt`;
the certificate names served for admin.quillmd.com, cpt.quillmd.com and app.quillmd.com (openssl s_client against 127.0.0.1:443, as post_check_r32.sh reads them);
`bash /home/claude/cpt-r32-20261201/release/key_copy_r32.sh read` (the key block below).

baseline_r32.sh is release 3's baseline_r3.sh unchanged, run at its full sha256: release 3's rows and the rows beneath them
(release 2's, release 1's, the admin move's and the install judge's), now with release 3's six tables, six columns, two
named indexes and the index counts present. Release 3.2 adds no row.

**The rows set aside** by every comparison of this declaration (baseline_compare_r32.py, which pre_app_r32.sh and
baseline_diff_r32.sh run, and post_check_r32.sh), because ordinary use and the daily maintenance move them by themselves -
the list judged again for release 3.2 and found release 3's word for word: live runs release 3, whose ordinary use and
maintenance write the same tables release 2's did - read_at, last_audit (the newest audit event's row), login_attempts,
sessions, r1_table studio_accessrecord, r1_table studio_accessrecordrepeat, r1_table studio_ratewindow, r1_table
studio_sessionaccountlink, r1_table studio_securityevent, table_rows studio_accessrecord, every table_bytes row,
last_maintenance_daily, last_maintenance_weekly, web_db_connections and web_db_connection_ages. Each is still read, and kept
in that run's reading file (baseline_diff_r32.sh's baseline-r32-before-preflight-<stamp>.txt and pre_app_r32.sh's
baseline-r32-pre-app-<stamp>.txt, each named with its sha256 in its output; post_check_r32.sh's baseline-r32-after-<stamp>.txt);
section 6's four tables are held to release 3's 100-times bound before app, every security event since the Baseline
reading is read by name after app (any but the scheduled maintenance's a finding: release 3.2 imports nothing), and the
web's connections are gated before app as release 3's web holds them and after it as release 3.2's.

**The coding rows** (release 2's ruling Q7; release 3's D-X-78 (c): a code job queued or running is a wait, never a
declared pause): the rows a member's coding moves - a retry or answers to the coder's questions, the round they start, its
code job and its two sends - judged again for release 3.2 and found release 3's: with the answer step off, release 3's
coding path writes release 2's events and the coder's two purposes. They are: the totals jobs, provider_runs,
provider_runs_sent, audit_events, studio_codinground, studio_codinganswer, encounters_coded, table_rows studio_codinground,
table_rows studio_providerrun and table_rows studio_codinganswer; the gate rows jobs_active, jobs_code_active and
runs_reserved_or_sending; the per-state rows job code, jobs_code and encounter_state; the coding runs' rows (run,
run_participant and runs_coding of the purposes coding_reader and coding_checker); and the audit events of the coding path,
audit_event answers.recorded, coding.round_queued, coding.round_done, coding.round_failed, provider.sending,
provider.finished, provider.counting and provider.count_failed. Between the Baseline reading and pre_app_r32.sh they may
differ only as a finished coding moves them (baseline_compare_r32.py); each moved row is named in the pre-app log, and
post_check_r32.sh and app's counts are then judged against the reading that run kept. A decision, an export, an upload, a
stop or a resume, a reconcile, a hold, any other job kind, run purpose or audit event is not a coding row.
Every other row is compared exactly.
<!-- The block below: baseline_r32.sh's output exactly, each line indented four spaces, from its read_at line up to the
co-tenants reading (pre_app_r32.sh, baseline_diff_r32.sh and post_check_r32.sh extract that span with awk and diff it with
the declared baseline file). Expected: studio_migrations 28, studio_migration_last 0028_r3_run_lookups, release 2's five
index rows and release 3's two valid, release 3's six tables present (studio_diagnosisrelease 3, studio_diagnosiscode
294,775 at release 3's install), its six columns present, r3_indexes 22 and r3_indexes_invalid 0, two reference_source rows,
encounters_round_state_outside_eight 0, jobs_code_active 0, web_db_connections at most 4, a last_audit row holding a time;
containers cpt-studio-web (127.0.0.1:9150->8000/tcp, healthy) and cpt-studio-worker of release 3's image,
cpt-studio-converter of the same image, cpt-studio-db postgres:17.11-alpine on 127.0.0.1:55451; quillmd-cpt release 3's
stage for 9150. -->

    read_at 2026-12-02T14:12:32Z
    transaction_read_only on
    encounters 105
    revisions 106
    source_files 99
    contexts 106
    routing_runs 116
    provider_runs 319
    provider_runs_sent 283
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 1579
    reports 209
    jobs 669
    jobs_active 0
    users 12
    memberships 10
    workspaces 3
    login_attempts 193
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
    run_participant anthropic coding_checker succeeded 16
    run_participant anthropic coding_reader succeeded 16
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
    encounter_state no_codes 4
    encounter_state ready 5
    encounter_state ready_for_review 8
    encounter_state reviewed 33
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 16
    run anthropic coding_reader succeeded t f 16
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
    job code succeeded 16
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
    last_audit coding.round_done 2026-12-01T04:59:31Z 119581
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
    current_context_by_version none 17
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
    studio_codinground 16
    studio_codinganswer 0
    studio_codedecision 20
    studio_exportartifact 15
    jobs_code succeeded 16
    runs_coding coding_checker succeeded 16
    runs_coding coding_reader succeeded 16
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
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event coding.round_done 16
    audit_event coding.round_queued 16
    audit_event context.changed 17
    audit_event decision.recorded 83
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 105
    audit_event export.created 15
    audit_event member.password_changed 2
    audit_event operator.member_added 3
    audit_event operator.password_reset 2
    audit_event operator.viewed 134
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 8
    audit_event provider.finished 283
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 283
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 173
    r1_table studio_accessrecordrepeat 15
    r1_table studio_securityevent 26
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 53
    r1_table studio_onetimetoken 3
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 16
    encounters_round_state_outside_eight 0
    jobs_code_active 0
    table_rows studio_encounter 105
    table_rows studio_providerrun 319
    table_rows studio_codinground 16
    table_rows studio_accessrecord 173
    table_bytes studio_encounter 237568
    table_bytes studio_providerrun 9003008
    table_bytes studio_codinground 425984
    table_bytes studio_accessrecord 401408
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-01T19:07:04Z
    last_maintenance_weekly 2026-11-25T19:04:14Z
    web_db_connections 4
    web_db_connection_ages 2704,2279,851,365
    table_rows studio_codinganswer 0
    table_rows studio_user 12
    table_bytes studio_codinganswer 57344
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
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

    $ docker ps -a --filter label=org.quillmd.cpt-studio=1
    cpt-studio-worker 2aed78f1ad9d Up 41 hours 8000/tcp
    cpt-studio-web 2aed78f1ad9d Up 41 hours (healthy) 127.0.0.1:9150->8000/tcp
    cpt-studio-converter 2aed78f1ad9d Up 41 hours (healthy) 
    cpt-studio-db postgres:17.11-alpine Up 6 days 127.0.0.1:55451->5432/tcp
    $ docker image inspect cpt-studio:04cce3303c02
    sha256:2aed78f1ad9d3d1518964e3ca6fd5cb0f11c3bfb725733c73c0ccc9dc6f60ea3 04cce3303c025dc825cf7d06dbf56389241164dd
    $ sha256sum (nginx)
    b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb  /etc/nginx/sites-available/quillmd
    3532f50c8f7420c415962195be7635748d97d4b9c423df5d8190ba7fe12e578d  /etc/nginx/sites-available/quillmd-cpt
    readlink: /etc/nginx/sites-available/quillmd-cpt
    $ certificates served (subject CN)
    admin.quillmd.com subject=CN = cpt.quillmd.com notAfter=Feb 21 18:19:31 2027 GMT 
    cpt.quillmd.com subject=CN = cpt.quillmd.com notAfter=Feb 21 18:19:31 2027 GMT 
    app.quillmd.com subject=CN = quillmd.com notAfter=Mar  1 09:29:18 2027 GMT 

**The coder's key, by metadata only** (D518; `bash /home/claude/cpt-r32-20261201/release/key_copy_r32.sh read` at `2026-12-02T13:11:54.288783616Z`, after the owner replaced the source; lstat in the installer's root-helper pattern - its pinned image, no network, both folders mounted read-only - neither file opened). The source must already be the rotated one (its mtime at or after 2026-11-02T05:43:50Z: D518 read the old source as changed at 05:43:49Z, 125 B, and the installed copy at 05:59:06Z, 125 B), root 0600 in the root 0700 directory; the copy the old one (10150:10150 0400, older than the source). key-copy removes the copy only when live is exactly these rows (key_copy_r32.sh check, then remove); pre_app_r32.sh and post_check_r32.sh hold the source to its row and the new copy to the rotation:

    --- key
    key read_at 2026-12-02T13:11:54.288783616Z
    key sources_dir dir 0 0 0700
    key source file 0 0 0600 125 2026-12-02T06:03:00.337054413Z 1505209
    key copy_dir dir 0 0 0700
    key copy file 10150 10150 0400 125 2026-11-02T05:59:06.285575826Z 986538
    key copy_staged absent
    --- key end

## Expected changes, per phase

- preflight (and each preflight again): its receipt alone (and the log lines every phase appends under /var/log/cpt-studio).
- key-copy: /etc/cpt-studio/anthropic-credentials.env, the old copy the key block names (its inode 986538), unlinked - never opened - and nothing else; its log holds the rows before and after, `key removed copy <inode>` and `KEY-COPY REMOVED <UTC> <inode>`.
- secrets: its receipt - etc_dir present, the app.env/db.env set present (nothing written), coding_credentials.anthropic `created` from a `present` source with key names `["ANTHROPIC_API_KEY"]` alone (the copy read back equal to its source inside the installer's helper), the legacy interpreter copy reported as it is; the new copy /etc/cpt-studio/anthropic-credentials.env, 10150:10150 0400, the source's size (125 bytes), a new inode, written inside the act's key window (key-copy's start to secrets' end).
- image: cpt-studio:706f9221a313 built from the revision (its receipt names the new image id, read by the post-check; the converter's self-test); release 3's image kept.
- converter: release 3's converter (04cce3303c02) replaced by the revision's, healthy, sealed (no network, the convert volume alone); a conversion in progress finishes first.
- app: the blue/green switch 9150 to 9151 (S1 to S6), the web and the worker on the revision's image, coding live at effort high, the four settings of the second line (ICD10 checker) in both containers and in the receipt's features, no CPT_STUDIO_CMS_FACTS; the migration step applies nothing (migrate_attempts 1); the recompute of the stored list states changes none (states_recomputed.changed `{}`: studio/state.py is release 3's); release 3's parked pair removed after its logs are kept; release 3's web named in the receipt's replaced.web (its image and revision); nobody signed out; every availability sample 200 (app's receipt: samples above 0, non_200_count 0); the worker binding the new copy alone, read-only, started after it was written.
- passages: nothing changed (the importer is idempotent and F's passage files are release 3's: "already loaded").
- verify: ok, against the preflight after converter.

**Database deltas against the baseline:** none. Release 3.2 changes no table, column, index or row: no migration, no import, no passage change, no state recomputed differently; the expected-deltas file is therefore EMPTY - `(umask 077; awk '/^[*][*]Database deltas against the baseline:[*][*]/{d=1} /^The rows set aside/{d=0} d && /^    [^ ]/{sub(/^    /,""); print}' /opt/meddoc-pro/.worktrees/cpt-r32-act-20261202/docs/foundation/mutations/20261202-cpt-studio-release-3-2-install.md > /home/claude/cpt-r32-20261201/release/expected-deltas-20261202.txt)` writes an empty file, and post_check_r32.sh holds it to this paragraph - so after app, passages, verify and the structural live check, every row of the reading app ran on is unchanged but the rows set aside (and those of a member's own activity, named in the report): every count, every account, membership, workspace and category, the password-hash digest, every audit event count, the encounter states, the jobs and runs, the reference sources and passages, release 3's six tables and their counts (the ICD lists 3 releases and their rows), release 1's tables but the five set aside, release 2's five indexes and release 3's two valid, encounters_coded, encounters_round_state_outside_eight 0, jobs_code_active 0, the tables' rows, r3_indexes 22 and r3_indexes_invalid 0, the database container's cgroup and HostConfig rows. **The clinical-count row: encounters 105, encounters coded 16, coding rounds 16, decisions 20, exports 15 - identical before and after the act and the post-check** (app's own install counts, read before its switch, equal to the reading app ran on).
The rows set aside by this comparison are the Baseline section's.

## After the install: the live check (ordinary use, not a phase)

1. Structural (step f, right after verify; release 3's check unchanged, read-only but for the read records, sign-in rows
   and rate windows a member's reads make, all set aside): `python3 -I /home/claude/cpt-r32-20261201/release/live_check_r32.py --tree /opt/meddoc-pro/.worktrees/cpt-r32-act-20261202/cpt-studio --revision 706f9221a31307a2a6e29f41cce1863a51a2a84f --customer-credentials /home/claude/.cpt-studio/agent-credentials.json --encounter 6c450473-ceb7-4f06-8660-d5794a3cb777 --out /home/claude/cpt-r32-20261201/release/act/live-check-20261202`
   -> every check passes (exit 0). The credentials file is read by the script by its path; no person opens it.
2. The post-check (step g; below).
3. The walk document (step h, AFTER the post-check, so its rows are never in the post-check's comparison): the install's
   ONE paid send, which also proves the new key works - `python3 -I /home/claude/cpt-r32-20261201/release/live_check_r32.py --tree /opt/meddoc-pro/.worktrees/cpt-r32-act-20261202/cpt-studio --revision 706f9221a31307a2a6e29f41cce1863a51a2a84f --customer-credentials /home/claude/.cpt-studio/agent-credentials.json --walk-document /home/claude/cpt-studio-completion-20261106/gemini-migration/proof-d352/inputs/gi-01.txt --allow-paid-send --out /home/claude/cpt-r32-20261201/release/act/walk-20261202`
   (the walk's own synthetic gi-01.txt, pinned by name, 2,947 bytes and sha256 40167001199e7621...: D366 coded it as the
   recorded walk document gi-01, D367 kept it) -> its round done, at least one code row with release 3's keys, at least one
   diagnosis; then `bash /home/claude/cpt-r32-20261201/release/walk_check_r32.sh --after <its walk_document_id> <app's S4>`
   -> WALK UPLOAD OK: the new document in the walk practice, made after S4 by the walk's agent, its one round done with
   ICD-10 checker and no CMS facts, its reader's and checker's sends each succeeded, sent, HTTP 200, after S4. Its rows -
   one upload's encounter (with its revision and file), its code job, its one round, its two sends and their audit events
   (encounter.created, coding.round_queued, provider.sending, provider.finished, provider.counting or count_failed,
   coding.round_done), and the encounter's state and coded count - are the only rows the afterwards reading (step k) may
   show beyond ordinary use, each named by kind in the act's report; anything else there is the finding.

## The access log, the hour before against the hour after (counts and milliseconds only)

`bash /home/claude/cpt-r32-20261201/release/access_report_r32.sh act` (REV and DECL as the act's; its sha256 compared with The package as run first), once S3 + 1 h has passed (it refuses before): release 3.2's first hour from S3, the hour before S1 beside it as context only; any 5xx to a request but /health/, on either host, is STOP AND JUDGE (release 3's rule, D-R2-55's count); every /health/ 5xx listed is read by hand into the act's report -> "none to judge", exit 0.

## Then: the owner's own look (class c): not asked, D458

No question goes to the owner (D458: "dotn ask me question"). This session's id and "not asked: D458" are written to /home/claude/cpt-r2-20261125/lead/STATE.md and go into the act's report; his own word, whenever it comes, is recorded verbatim with its time. His 120 documents then run on his dashboard (D517), a separate step outside this act.

## Must not change

Every encounter and every row of every table but the rows set aside and a member's own activity (named in the report) -
no migration, no import, no state recomputed differently; every account's kind, activity and memberships, every workspace
and category, every operator grant row and revocation, and every password hash (the digest); the decisions, coding
rounds, answers, exports, reference sources, facts and passages; release 3's ICD lists; every release-1, release-2 and
release-3 control the post-check reads (the cookie names, HSTS, no Server version, the console's 404 on the doctors' host,
/health/'s digest form, the database's statement logging, the converter's seal, ops-agent's revoked grant, the web's limits
and processes, the connections' rule, the record equation, the session policy); the database container - its id, image
and start (1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z), ports, capabilities, mounts, limits and cgroup - and its data volume; the files volume;
every file in /etc/cpt-studio/ but the coder's copy (removed and made anew from the rotated source) - app.env, db.env, the
earlier copies (Corti's, the participants', the legacy interpreter's) untouched; the key's source file and its directory
(the owner's; the act never writes them); every nginx vhost but quillmd-cpt (whose bytes become STAGE_9151, release 3's own
template for the other port), the quillmd vhost its pinned after state; nginx.conf and conf.d; every certificate lineage
and the ACME account; QuillMD's containers and answers; the co-tenants' routing (scripts/check-cotenants.sh); every image
(nothing is removed; release 3's converter and its parked pair's containers are, after their logs are kept); the
environment the app writes but ICD10 (AUTO_ANSWER off, ANSWER_EFFORT high, FEATURE_SPECIALTIES all, coding live at effort
high, the owner's two figures) and no CPT_STUDIO_CMS_FACTS.

## Validation per phase

Each phase's receipt read before the next (`python3 -I /home/claude/cpt-r32-20261201/release/receipt.py 706f9221a31307a2a6e29f41cce1863a51a2a84f <phase>`; key-copy's rows in its log); act_r32.sh enforces the order (preflight, key-copy, secrets, image, converter, preflight again, pre-app, app, passages, verify) and refuses image unless the secrets receipt says the copy was created from the rotated source; pre_app_r32.sh holds the key's metadata after secrets (the source as declared, the copy new inside the act's key window) and ends PRE-APP PASS; post_check_r32.sh ends exit 0 with unexpected differences 0 (two-directional: the image ids, the ICD10 value and the key's metadata changed exactly as declared, nothing else moved; the clinical counts identical); the walk document's check ends WALK UPLOAD OK; the access report ends "none to judge".

## Rollback per phase, and its limits

- preflight, verify, image, passages: nothing to undo (the image is kept).
- If the act stops after secrets and before app's switch (an image, converter or pre-app stop), live keeps serving release
  3's pair, its worker still sending with the old key its mount holds; the new copy waits on disk (a restart of that worker
  would bind it, release 3's code with the new key), and the continuation's app starts release 3.2's worker on it.
- key-copy and secrets: no undo - the old key's copy is gone and the old key is the owner's to revoke or keep. A key-copy
  the helper refused changed nothing (its rerun with a recorded decision after a newer preflight); a secrets that failed
  after key-copy leaves no copy: the running release-3 worker keeps sending with the file it was started with (its mount),
  but a restart of it would not start (its bind source missing) until secrets succeeds - secrets' rerun with its recorded
  decision after a newer preflight, at once (ops/INSTALL.md: a staged .anthropic-credentials.env.new from an interrupted
  secrets is deleted by hand first). The source is the owner's and is never touched.
- converter: release 3's converter is replaced by the revision's; taking it back is release 3's own converter phase under a
  new declaration. A converter that stays unhealthy after app fails every Word round as busy and refuses the switch-back:
  release 3's limit, kept.
- app before the switch (S1, S2): the installer's undo; after it (S3, S4): the installer's own undo returns release 3's
  pair when it can; otherwise `rollback-app` by hand through the door, act_r32.sh refusing it -
  `(cd /opt/meddoc-pro/.worktrees/cpt-r32-act-20261202 && RULED_ACT_MAX_SECS=9000 bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261202-cpt-studio-release-3-2-install.md -- python3 -B cpt-studio/ops/install.py --phase rollback-app --revision 706f9221a31307a2a6e29f41cce1863a51a2a84f --receipts /home/claude/cpt-studio-install-20261023)`
  - under release 3's rules (no worker started by hand but by a decision in words; nobody reloads nginx before the
  recovery). No migration ran, so release 3's pair runs on the database exactly as it left it.
- **After a successful app the incident path is `switch-back`, to release 3's pair** (04cce3303c025dc825cf7d06dbf56389241164dd,
  its image sha256:2aed78f1ad9d... kept) in the modes its own app ran (its receipt: coding live; Corti, the participants and
  the interpreter disabled): a fresh preflight, then
  `SWITCH_BACK_DECISION_FILE=/home/claude/cpt-r32-20261201/release/reasons/switch-back-1.txt bash /home/claude/cpt-r32-20261201/release/act_r32.sh switch-back`
  (arguments `--provider-mode disabled --coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md`;
  the decision in its 0600 file, written with an editor or the Write tool, never on a command line): release 3's pair returns
  on 9150 through STAGE_9150, and the stage stays. **Its limits, named here so the next incident finds them:**
  1. **ICD10 `checker`, not `on`**: the switch-back starts release 3's web (B2) and worker (B8) anew with THIS installer's
     runtime_env (install.py switch_back_services: each given feature_settings_env), so release 3's code runs with the
     act checkout's ICD10 'checker' - release 3's own checker mode, which release 3's settings accept and which never ran
     on live (release 3 installed 'on'). Release 3 exactly as it ran (ICD10 on) needs release 3's own app from its own act
     checkout (installer ICD10 'on') under a new declaration.
  2. **The new key, not the old**: the switch-back's worker is a new container, so its bind resolves the copy as it then
     stands - the new key. A switch-back does not restore the old key, and does not cure a key the provider refuses
     (step h's failure): that is the owner's to fix (class d: keys) - he places a working key, and the rotation runs again
     (key-copy, secrets, app) under a new declaration.
  3. release 3's switch-back rules and limits, kept: it refuses while this revision holds a coding run whose outcome is
     unknown and not reconciled (undo_hazards; the owner's reconcile on the console, told to him in one line, not asked:
     D458); the close ends release 3.2's queued and running coding jobs (failed, with its note) and leaves each one's
     round as its own stage would have left it (install.py CLOSE_STAGES, studio.jobs.abandoned_outcome): unknown while a
     send of it may have reached the provider with no outcome known, failed with a send's own kind when one failed, else
     cancelled - resumable. A round coded with an ICD-10 mode is resumable like any other: release 3's image reads a
     round's ICD-10 mode (its studio.jobs.round_icd10), so release 3's D-X-102 failing close, made for a way back to
     release 2, does not apply; a member's Resume on release 3's web then codes it with release 3's code, release 3.2's
     fixes not applied to it. Release 3's put-back recomputes the states by its own rules; open pages carry on (the client
     version is release 3's in both); nobody is signed out.
  A switch-back is an incident: short, recorded, and followed by a switch forward under a new declaration (act_r32.sh
  refuses app after a successful switch-back).

## What is not claimed

- No paired on/checker comparison of release 3.2 exists (D-R32-7's residual, D502 (2)): the checker setting goes live on
  the owner's D500, not on a measured gain; the owner's 120-document run measures fixes 1 to 7 and the wording together,
  not the reference facts (CMS_FACTS off, D517).
- The walk document proves that one coding round of one synthetic note succeeds on the new worker with the new key (its
  two sends answered 200), not accuracy, and not that the old key is revoked (the owner's).
- The key's rotation is proven by metadata (the source's mtime after 2026-11-02T05:43:49Z, the copy made anew inside the
  act's key window from it, the secrets receipt's `created`, the worker started after it) and by the walk document's sends -
  never by reading the key. That the new key differs from the old one is the owner's statement (D518), not read.
- The live-only risks of F's round-2 repair are those the final refutation named (the final refutation of F's round-2 repair and its live-only risks (D519; one agent, lens and verifier, every finding reproduced on exports; /home/claude/cpt-r32-20261201/final-refute/): nothing new bites only on the live site; three low findings (F-r2-0-1's every-review half untested; F-r2-0-0's mixed shape; V7, a correction adopted on a line its round asks about), repaired with the flaky SignInRowsTests plan test (D523; /home/claude/cpt-r32-20261201/final/REPAIR-2.md; the rulings first, e2e2bd6d3); the replay of acc120's 169 rounds moves no line; the request pins moved 0 of 196); the rehearsal's
  not-rehearsed items: /home/claude/cpt-r32-20261201/rehearsal/REHEARSAL_RESULT.md (D521, D-R32-9; 2026-12-02 09:00-09:45Z, the test copy cptg-*-9942, synthetic only, coding replay): forward (cpt-studio-test:a0e3a391682c with live's settings ICD10 checker, AUTO_ANSWER off, CMS_FACTS off), back (release 3's cpt-studio-test:04cce3303c02 on the same database), forward again - health, sign-in, the list and every document's page and bundle 200 (the last forward's bundles 429 by the member limit, 10 per 10 minutes); the worker's Docker health on test copies reads unhealthy for both revisions (environmental); NOT rehearsed: the key's removal (key_copy_r32.sh acts on live's folders only; 95 checks on throwaway folders; its read at 09:35:33Z), the installer's phases (release 1-3's, unchanged but the ICD10 constant), a coded round.
- The key's removal is not rehearsed: key_copy_r32.sh is pinned to live's own folders, so no rehearsal runs its `remove`;
  its program was run against throwaway folders (tests/t_key_copy.py: every refusal leaving the copy as it was, the one
  unlink, never an open of either file) and its docker wrapper against a stub, never on the helper image itself - the
  first run of the program on that image is this act's key-copy, its `read` before the commit (RUNBOOK-r32.md item 9) the
  first sign that the image starts it and prints the rows.
- Release 3's recorded limits stand unchanged unless a fix names one (its declaration's What is not claimed).
- The switch-back's three limits above.

## ePHI security evaluation (register A28)

**What changes, and its effect on confidentiality, integrity and availability.** The coder's output changes (fixes 1 to 7);
the checker's request also carries the official ICD-10-CM list's facts for the codes the first coder wrote (public data, no
patient detail); no new store, flow, vendor or person; the API key is replaced by the owner's, its value never read or
printed by anyone in this act. Availability: the blue/green switch keeps the site serving (release 3: 306 samples, all 200).
**The ePHI stores and flows touched (named, never their contents).** Stores: the cptstudio database (no schema change), the
files volume (unchanged), /etc/cpt-studio (one credentials file replaced). Flows: the worker to Anthropic (the same).
**The residual risk, dated, for the security official** (D411: the owner): 2026-12-02: release 3's residual list
as it stands, with release 3.2's: the checker setting without a paired measurement; the key rotation's window (until S4
the running worker uses the old key); the switch-back's three limits. Never asked (D458).

## Stop conditions

- A script of the package not the one "The package as run" names (sha256, first 16): act_r32.sh refuses a changing phase
  (exit 9); post_check_r32.sh refuses (exit 2).
- The key block not in its form, or live not exactly it (the source not rotated, the copy not the old one, a staged copy):
  key-copy refuses, nothing changed.
- The secrets receipt not saying `created` from a present source with ANTHROPIC_API_KEY alone: image refuses (exit 10),
  the old pair serving.
- BASELINE DIFFERS or STOP before preflight; PRE-APP STOP before app (a pending migration, a moved row, a gate, the key not
  as the rotation leaves it); any UNEXPECTED line of the post-check; WALK UPLOAD STOP or the walk document's round not
  done - a send answered 401 or 403 is the provider refusing the key (the incident above, the owner told - class d); a
  round failed busy (429 or 529: the provider's load), one that never settled, or any other failure says nothing about
  the key: a stop until judged, no key fault told; a 5xx in release 3.2's first hour (STOP AND JUDGE).
- A difference that is not in this declaration is THE FINDING (AGENTS.md), whatever its explanation sounds like after
  the fact; a clinical count that moved is never explained away.
