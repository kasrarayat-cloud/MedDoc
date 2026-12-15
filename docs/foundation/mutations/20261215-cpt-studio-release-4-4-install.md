# Prospective declaration: CPT Studio release 4.4 (acd18b7a8eba to c17aba6df8f6), Dictation's table sections and Auto mode - the vein duplex note's tables with their note-blind checker, and a dictation whose note type is read from the doctor's words - with CPT Studio's Django 5.2.20 - blue/green over release 4.3 with the site kept online: one migration (a column with a database default), no secret, no nginx change, billing off, Dictation as release 4.3 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261215-cpt-studio-release-4-4-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says
who fills it and from what read); act_r44.sh refuses the committed declaration while one is left. The binding lines
below - the revision, the pair this act replaces, the act checkout in parentheses, the package as run, the feature,
billing and payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 4.4
runs no access act), the stages, the Baseline block, the database container's line below it and the deltas table (FOUR
rows: release 4.4's one migration and its column) - are read by act_r44.sh, pre_app_r44.sh, baseline_diff_r44.sh,
post_check_r44.sh and live_check_r44.py in exactly these forms. Derived from release 4.3's committed declaration
(docs/foundation/mutations/20261212-cpt-studio-release-4-3-install.md); the draft's own consistency is held by
tests/t_docs_r44.py and tests/t_decl_r44.py. The revision is PR #1570's merge commit c17aba6df8f6, to which the package
was repointed after #1570 merged (REPOINT-r44.md; REPOINT-RECORD-20261214T203518Z.md). -->

Authority: the owner's rulings on Dictation's Auto mode and its table sections as lane B recorded them (the lead's D777 -
Auto mode -, D889 - the table checker -, D862 (R) - the claim kind release 4.3 never replays -, D795 - the client build
the release that lands second keeps -, D901 - the paid validation of the table checker and its referee, 26 notes -, D910 -
B6o's greens), the lead's D913 (release 4.4 is lane B merged with release 4.3) and D914 (CPT Studio's Django pin 5.2.17 ->
5.2.20, after D865's advisories), D868 (release 4.3 installed and live) and D458 (no questions: decide, do, record; money,
keys and deletion of data stay the owner's). Standing authority (AGENTS.md: build, prove, ship, record); the ruled act
through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.3's installed revision to the revision)

`acd18b7a8ebac82dabc9abef711826876e53506d..c17aba6df8f6cb000905fe653a52712f26155627`: 165 files changed, 45523 insertions(+), 818 deletions(-); first-parent merges #1570 (c17aba6df, feat/dictation-tables-auto-20261208, "Release 4.4: Dictation Studio table sections and Auto mode, with release 4.3 merged and Django 5.2.20"), #1574 (8300a6d77, docs/cpt-r43-act-report-20261212, "Report CPT Studio release 4.3's install and live check"), #1571 (0b5d3933b, docs/cpt-r43-declaration-20261212, "Declare CPT Studio release 4.3's install and the database swap restore") and #1572 (0899e5f1c, fix/rebuild-django-5-2-20-20261212, "Bump the rebuild's Django to 5.2.20 (nine published advisories block main's required audit)") - four, newest first; #1574 the one file docs/deploy-reports/20261212-cpt-studio-acd18b7a-release-4-3-install-and-live-check.md (+206) and #1571 the two files docs/foundation/mutations/20261211-cpt-studio-db-swap-restore.md (+67) and docs/foundation/mutations/20261212-cpt-studio-release-4-3-install.md (+635), docs-only; #1572 the one file rebuild/requirements.txt (+1 -1, the rebuild's own Django pin) - NOT docs-only, but outside cpt-studio/, the door and the co-tenant check: nothing this act builds or installs; #1570 the other 161 (+44614 -817) - 106 under cpt-studio/tests/ (+34664 -222), 54 more under cpt-studio/ (+9930 -595: the product, with its one migration file dictation/migrations/0007_choose_mode.py, ops/install.py +3 -1, requirements.in +1 -1 and requirements.txt +3 -1 - Django==5.2.17 -> Django==5.2.20 in each, and a two-line comment in requirements.txt - and studio/client_contract.py's VERSION) and docs/foundation/rulings/2026-10-23-cpt-studio-gi.md (+20); cpt-studio/deploy/ unchanged (git diff --quiet rc 0); DELTAS-r44.md (sha256 ccaebeb086119fac) re-read at the revision: its candidate block names c17aba6df8f6cb000905fe653a52712f26155627, the same 165 files, the image inputs cpt-studio/requirements.in and requirements.txt, and the hashed static names of STATIC_HASHES - written from DELTAS-r44.md and `git diff --shortstat acd18b7a8eba... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.3 named (DIFF_MERGES: #1570, Dictation's table sections and Auto
mode; beside it #1574 and #1571, docs only, and #1572, the rebuild's own Django pin - outside cpt-studio/, the
door and the co-tenant check, so nothing of it is built or installed by this act); the deploy diff none (deploy/ unchanged since release 4.3: INSTALL-DELTA row 7);
ONE migration, dictation 0007_choose_mode (AddField Dictation.choose_mode, CharField(10), NOT NULL, default and db_default
'doctor'; studio stays 0031); the requirements Django 5.2.17 -> 5.2.20 in cpt-studio/requirements.in and requirements.txt
and nothing else (D914); the client build `customer-2026-12-10` -> `customer-2026-12-09`; the installer's one change, the
route word `choose-type` (INSTALL-DELTA row 8); one new route, `POST /api/dictations/<uuid>/choose-type`; the worker's
stage kinds unchanged (`code, date`).

Revision to install: `c17aba6df8f6cb000905fe653a52712f26155627`, PR #1570's merge commit on main (lane B at the final head 1a7aab81930810f20a2cab663857ab41c4298676 - B6p's
head with M0 merged, the Django pin and B6q's two commits, 2c40d54ba and 1a7aab819 - its tree the final head's on the install paths: REPOINT-r44.md). Release 4.3's
installed revision, the pair this act replaces: `acd18b7a8ebac82dabc9abef711826876e53506d` (installed 2026-12-12, D868:
image cpt-studio:acd18b7a8eba = sha256:fece926692aedbdfa7dedfe81c59d931d2dd87ea89aaf4518f3fe445882daeaf, its web on
127.0.0.1:9151 behind STAGE_9151; read before app by pre_app_r44.sh: the running web's and worker's revision labels, the
web on 127.0.0.1:9151; anything else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r44-act-20261215), every phase through /home/claude/cpt-r44-20261214/release/act_r44.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261215-cpt-studio-release-4-4-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision c17aba6df8f6cb000905fe653a52712f26155627 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r44.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r44.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r44.sh its
own five, a difference a bound stop): act_r44.sh f7f65817853455b6, pre_app_r44.sh 5cb8b58fc4cf937c, post_check_r44.sh
948f7198bcced3ad, baseline_r44.sh 73f3ca74c77cd84a, baseline_compare_r44.py 77a3e6f9653436f2,
baseline_diff_r44.sh 51f1354c91cfb843, live_check_r44.py 3b1aea0a6e0af8e8, access_report_r44.sh 5338f71109ff3e90,
flat_credentials_r44.py 9d038a28c2b221cf, and the reads made around the act, held_check_r44.sh dc4494ff2c548b80,
main_diff_r44.sh bbbbaefcf4559ae6 and switchback_read_r44.sh b0dd1f69ad3a7b23; release 4.3's
baseline_r43.sh b19a29e646be2459, unchanged, run by baseline_r44.sh only at its full sha256 (and the chain under it, each
at its own pin).

Only that paragraph binds the package: act_r44.sh and post_check_r44.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on`.
(The revision's installer's six literals, release 4.3's: release_r44.json six_settings; AUTO_ANSWER off, so no D-F-45 line.
No setting, environment name or installer argument switches Auto mode or the table sections: INSTALL-DELTA row 9.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by release 4.3 and unchanged here: app's line names both modes live again, so the
restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 4.2's act switched the five
practices on, D768, and release 4.4 runs no access act; act_r44.sh and post_check_r44.sh refuse such a line.)

The stages: STAGE_9150
`5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` and STAGE_9151 `994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.3's, 5939fd71656a... and 994705fe8e61..., deploy/ unchanged since
release 4.3; quillmd-cpt holds STAGE_9151 before app, written by release 4.3's app, D868; app's S3 writes STAGE_9150).

## The phases, in order (act_r44.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.3's on 9151).
2. `image` - the revision's image `cpt-studio:c17aba6df8f6`, built as the installer builds it (its requirements layer
   Django 5.2.20's: RE-RUN at the act - pip install against PyPI, about 19 s, PIP_LAYER_SECONDS - the rehearsal's own
   build never warms it for the act: the rehearsal extracts its context under umask 077, the installer with tarfile
   filter='data', and BuildKit's COPY cache key includes the mode), on baseline_diff_r44.sh's BASELINE PASS at most
   900 s old.
3. `converter` - the revision's converter (sealed, no network), replacing release 4.3's.
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r44.sh, not a phase - PRE-APP PASS: exactly one migration pending, dictation.0007_choose_mode) then `app` -
   `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live
   --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (dictation
   0007_choose_mode, judged safe by the installer: NOT NULL with a database default - INSTALL-DELTA row 2), the blue/green
   switch 9151 -> 9150, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

In Dictation Studio, every practice with Dictation on (the five) has, with no switch: Auto - a dictation started without
a note type, its type read from the doctor's confirmed words by the note writer's model (once or twice), or chosen by the
doctor at "Choose the note type" when the reads do not settle it; and the vein duplex note's new version, vein.duplex@3,
with table sections, each table note read by a note-blind table checker and, for the cells it disputes, a referee, before
the doctor reviews it. A new route, `POST /api/dictations/<uuid>/choose-type`, serves the doctor's choice. The coding path
and the bulk upload are release 4.3's; the owner's console Activity labels the new Dictation kinds, words four existing
Dictation labels anew ('Dictated note lines: ...' as 'Dictated note check: ...'), names four kinds release 4.3 shows raw
and shows each event's own detail keys - display only; every other surface is release 4.3's. Every open page reloads once (client build customer-2026-12-09).

## Cost and time

- At install: no paid send (the act sends nothing; the live check reads, never writes a dictation).
- After install, on the owner's Anthropic account, billing off (INSTALL-DELTA row 15): two new kinds of paid read, each
  reserved and counted in the dictation's spend under DICTATION_CEILING_USD - an Auto dictation's note type read once or
  twice (pick.py), and every table note's table checker read, plus the referee's reads for the cells it disputes
  (labels.py). D901 measured, on 26 notes: the checker $0.036 to $0.181 a note, the referee $0.041 to $0.064, about $0.46 a
  note with the checker. Lane B's whole paid lab is PAID-CHECKS.md's.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  measured with the host's build cache WARM: the rehearsal builds on the act's own docker host. The Django pin changes the
  requirements layer, and the act's image phase RE-RUNS the requirements layer - pip install against PyPI, about 19 s:
  PIP_LAYER_SECONDS. The rehearsal's own build never warms it for the act: the rehearsal extracts its context under umask
  077 (requirements.txt 0600), the installer with tarfile filter='data' (0644), and BuildKit's COPY cache key includes the
  mode - release 4.3's act re-ran its own pip layer the day after its rehearsal. ACT_MINUTES holds the layer: the
  rehearsal measured its image phase with that layer's cold build, never the warm rebuild).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 20 of 20 exited 0; checks: 1450 of 1450 passed; summary sha256 c61c613ffa36f509` - the lead's final run of the package as repair 2 left it, nothing beside it (D930): tests/run_tests.sh c17aba6df8f6cb000905fe653a52712f26155627, the revision compared in /opt/meddoc-pro/.worktrees/dict-tables-auto-20261208, 2026-12-14T23:26:51Z (the work folder's stamp) to 23:37:46Z (its summary /home/claude/cpt-r44-20261214/release/scratch/test-work-20261214T232651Z/summary.txt, sha256 c61c613ffa36f509b7f33045a22d3e569ab501ce1102e814bdd776bd80cdd59a; the console /home/claude/cpt-r44-20261214/lead/verify-run_tests-final-232651.log, sha256 0d58ee42409309dd): post_check 138, sim_act 235, rehearsal 223, baseline 41, pre_app 127, live_check 51, log_readers 40, decl 25, derive 100, lists 25, docs 81, act_refusals 37, pre_app_static 24, repoint 18, compare 67, baseline_diff 34, phase 12, flat_credentials 13, syntax 144 and repoint_apply 15 checks, each test exit 0 and every check passed; the mutation batch of record on this package as final, nothing beside it (2026-12-14T21:46:32Z to 22:51:40Z, D928): controls 19 of 19 passed, mutants 99 of 99 killed by their own check, each restored sha256-equal, every file of the package unchanged by the run (scratch/mutants-20261214T214632Z/summary.txt, sha256 b2bc9d547177f1dc); no file of the package outside scratch/ modified after 23:26:51Z but act/main-diff-r44-20261214T234517Z.console (this fill's CANDIDATE_TREE reading), and all 64 files of PACKAGE-NOTES.md's sha256 list equal to it (read at this fill, 2026-12-14T23:55:45Z)
- CANDIDATE_TREE: main_diff_r44.sh /opt/meddoc-pro/.worktrees/dict-tables-auto-20261208 c17aba6df8f6cb000905fe653a52712f26155627 c17aba6df8f6cb000905fe653a52712f26155627 at 2026-12-14T23:45:17Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; exit 0; console /home/claude/cpt-r44-20261214/release/act/main-diff-r44-20261214T234517Z.console, sha256 f4a486c62b41a9a9) - an identity by design: the candidate, act_r44.sh's CANDIDATE and release_r44.json's, is since repoint_r44.py's move (REPOINT-RECORD-20261214T203518Z.md) the revision itself, PR #1570's merge commit on main, whose whole tree is the final head 1a7aab819's (539f4e3b51c5e53708e5ab021a1ec1233d22df98 at both, read at this fill); a tree compared with itself proves nothing, so what proves this package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r44.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's
- SUITE_RESULT: what ran - no full run at the revision's own tree was made, and none is claimed: (1) the full suite at f41247e1714edf3dcfc6b3691caf2c06d05fff89 (m_suite44.sh, D919; Django 5.2.20: venv-r1's django-5.2.20, installed 12:42:03Z), one run under the suite slot, the worktree's changes 0 at its start and its end, 2026-12-14T12:44:13Z to 16:36:41Z (/home/claude/dictation-tables-auto-20261208/final-suite/logs/suite.summary, sha256 072f686bd776ab82): 1 Django, 12:44:13Z to 13:16:59Z - 249 modules, 8 workers, fresh databases, each exit 0 OK, Ran 5428 tests, skipped 3 (suite-django.summary lines 3781-4029, sha256 f3185650bbe448ab); 2 the browser modules one at a time with Playwright, 13:16:59Z to 16:09:29Z - 12 modules, 7 OK and 5 FAILED, each of the five by its Chromium's SIGTRAP at a full-Chromium launch and each OK alone on the same tree afterwards (BROWSER_GATE; suite-browser.summary lines 94-106, sha256 ba7bd195b32285d4); 3 tests.test_web_process alone, 16:09:29Z to 16:10:51Z - Ran 33, OK; 4 ops serially as the CI script runs it, 16:10:51Z to 16:21:17Z - exit 0, Ran 1502, OK (skipped=2); 5 verification, 16:21:17Z to 16:21:19Z - exit 0, Ran 49, OK; 6 node, 16:21:19Z to 16:31:41Z - app.test.cjs 313 of 313, billing.test.cjs 105 of 105, dictation.test.cjs 254 of 254, bulk.test.cjs 428 of 428, test_walk.cjs with Playwright 177 of 177 and as CI runs it 121 passed of 135 (14 skipped), each exit 0; 7 the CI script's own checks, 16:31:41Z to 16:36:41Z - 20 PASS, 0 FAIL (ci-checks.summary, sha256 b0da35ec4317c95e: manage.py check and makemigrations --check clean, the identity (28), release3 (400) and release4 (40) runs, require_ran over 264 logs 0 failed, the 13 ops modules, verification, the walk both ways, pip_audit No known vulnerabilities found); (2) B6q's targeted run at 1a7aab81930810f20a2cab663857ab41c4298676 (D919), its tree's status lines 0 at its start and its end, 2026-12-14T14:46:34Z to 15:09:05Z (/home/claude/dictation-tables-auto-20261208/b6q/logs/sweep.start, sha256 2bc7468eb51cf449): 96 modules, each OK exit 0, Ran 1894 tests (b6q/logs/sweep.summary, sha256 e292ca8f61ee2157) - 93 of the revision's 95 test_dictation modules, all but its two browser ones (test_dictation_page_browser and test_dictation_walk, which ran in (1)), the new test_dictation_table_round18 among them, and test_billing_reversal, test_r1_repair_a and test_r4_console - and node dictation.test.cjs 254 of 254 at that head (b6q/green/node-dictation-head.log, sha256 5039ddf0f4ceeb19, 14:49:51Z); (3) CI on PR #1570's head 1a7aab819 (secrets-scan, CI and cpt-studio each success: D923) and on the merge commit (CI_CITATION), whose runners skip every browser test; THE ARGUMENT, the lead's (release 4.3's D846 form): the revision's tree is the final head's - 539f4e3b51c5e53708e5ab021a1ec1233d22df98 at both (git rev-parse, read at this fill) - and D923 (DECISIONS.md line 25787): "its tree EQUALS 1a7aab819's (git rev-parse of both trees), so every proof of the head - the full suite's argument (D919), B6q's runs, rounds 18-19, PR CI - is a proof of the merge commit's tree"; the final head is f41247e17 and B6q's two commits, whose whole diff is cpt-studio/dictation/note/checks.py (+28 -11) and the new tests/test_dictation_table_round18.py (+332) (D919 line 25762; git diff --stat, read at this fill), read by round 19's identity lens as "no byte moved but the two sentences", "the changed text reaches only items[].label/detail and open[].kept_readings, nothing stored, sent or read" (D920 line 25766); and D927 (line 25814): "With D919's SUITE_RESULT argument (the tree equals 1a7aab819's: the full suite at f41247e17, the five browser modules alone, B6q's targeted run, PR CI and now main CI), the code gates of item 2 are all in."
- BROWSER_GATE: from the full suite at f41247e1714edf3dcfc6b3691caf2c06d05fff89 (D919; SUITE_RESULT), the run that made each: ops/test_walk.cjs with Playwright, ended 16:31:05Z, exit 0, `# tests 177 # pass 177 # fail 0 # cancelled 0 # skipped 0 # todo 0` (final-suite/logs/suite-node-test_walk.cjs.log, sha256 2172fc4cad3e7f48; as CI runs it, without Playwright, 121 passed of 135 with 14 skipped - CI's runners skip every browser test: suite-node-test_walk-ci.cjs.log, sha256 42fe37f744b2045e); the Chromium modules one at a time with Playwright in the suite's browser phase (final-suite/logs/suite-browser.summary lines 94-106, sha256 ba7bd195b32285d4): Dictation's, lane B's four, each OK - tests.test_lists 13:16:59Z to 13:20:43Z (Ran 64 tests in 208.851 s), tests.test_session_news to 13:21:14Z (5, 17.616 s), tests.test_dictation_walk to 13:24:01Z (3, 153.164 s) and tests.test_dictation_page_browser 13:24:01Z to 15:41:37Z (33 tests in 8241.843 s; Auto's choice and the table sections among them: test_a7_chromium_lists_and_takes_his_choice_of_the_type_and_names_and_changes_an_auto_notes_type, test_t8_chromium_draws_a_table_note_as_its_grid_and_signs_exactly_what_it_drew); release 4.3's eight: test_ax_browser OK 15:41:37Z to 15:45:00Z (189.166 s), test_hold_browser OK 16:00:55Z to 16:03:13Z (123.730 s) and test_stall_browser OK 16:06:31Z to 16:09:29Z (165.089 s); test_bulk_layout_browser (15:45:00Z to 15:48:54Z), test_d820_browser (to 15:50:14Z), test_empty_box_browser (to 16:00:55Z), test_redraw_browser (16:03:13Z to 16:04:58Z) and test_room_browser (to 16:06:31Z) FAILED in the run, exit 1, failures=1 each, each module's own log naming signal=SIGTRAP once - its Chromium died at a full-Chromium launch (D919: a transient abort under the run's concurrency, its exact cause not established and not claimed) - and each OK ALONE on the same tree f41247e17 (the worktree's HEAD from 12:41:54Z to 17:29:09Z by its reflog), /home/claude/dictation-tables-auto-20261208/b6q/logs/lead-rerun-*.log: test_room_browser Ran 1 test in 536.664 s OK (ended 16:24:45Z), test_bulk_layout_browser 350.999 s OK (16:31:29Z), test_d820_browser 909.532 s OK (16:46:53Z), test_empty_box_browser 1937.819 s OK (17:19:25Z) and test_redraw_browser 537.718 s OK (17:28:38Z), no SIGTRAP in any; these twelve modules, tests/frontend and ops/test_walk.cjs identical at f41247e17 and the revision (git diff --quiet, read at this fill) - no browser module ran at the revision's own tree
- CI_CITATION: read 2026-12-14T21:35:19Z by full SHA (c17aba6df8f6cb000905fe653a52712f26155627) and by branch main, both views the same three runs, each completed/success on that SHA (/home/claude/cpt-r44-20261214/lead/fill/reads/ci-citation-c17aba6df-20261214T213519Z.txt, sha256 fe2bb27b83073630; D927, DECISIONS.md line 25814): cpt-studio (push) completed/success, run 49378016121 (2026-12-14T19:53:20Z to 21:32:25Z; its one job 'CPT Studio checks and tests' success, 99.0 min, inside its 160-minute limit - the job whose step 'Checks, migrations, tests and dependency audit' runs scripts/ci/verify-cpt-studio.sh: the dependency audit green on Django 5.2.20, D914); CI (push) completed/success, run 49378016243 (19:53:20Z to 20:15:57Z; Marketing build 0.5 min, Fresh application tests 22.6 min and Private browser and accessibility 5.1 min, each success); secrets-scan (push) completed/success, run 49378017195 (19:53:21Z to 19:54:02Z; TruffleHog (verified-only, diff-scan) success, 0.7 min) - the three workflows the revision runs on a push to main (cpt-studio.yml, test.yml, secrets-scan.yml); no failed attempt named in the read, in D923 or in D927 (the read records no attempt number; each run's span is its longest job's own time); PR #1570's head 1a7aab81930810f20a2cab663857ab41c4298676, the revision's tree, read 19:52Z by full SHA and by branch (D923, line 25786): secrets-scan 49349089396 success (17:33:45Z), CI 49349089376 success (17:55:39Z) and cpt-studio 49349089423 success (19:37:35Z; its job about 124 min); merged by bash scripts/merge-pr.sh 1570 at 19:53:10Z, exit 0, MERGED as c17aba6df (D923, line 25787); origin/main c17aba6df8f6cb000905fe653a52712f26155627 in the worktree's refs (fetched 19:53:22Z; MAIN_DIFF at item 9 fetches again)
- REHEARSAL_RESULT: PASS - `rehearsal_r44.sh all` at the revision (R44_REV=c17aba6df8f6cb000905fe653a52712f26155627; r0 release 4.3's acd18b7a8eba, r1 c17aba6df8f6; REHEARSAL_DIR /home/claude/cpt-r44-20261214/rehearsal-1, a fresh folder) after its selftest (20:36:47Z: dk self-test 32 of 32 refused, 2 rehearsal shapes accepted), 2026-12-14 20:36:52Z to 20:42:31Z, its verdict `REHEARSAL PASS: every GATE line of both logs a PASS - live0, forward, bulk, back and again each passed every gate it writes, no GATE FAIL line; the load lines m, s, b and f every sample 200 (RUNBOOK-r44.md item 3)` (20:42:31Z, the console's last line); its steps `live0: 13 gate(s) passed, 0 failed` (20:39:13Z), `forward: 16 gate(s) passed, 0 failed` (20:40:19Z), `bulk: 7 gate(s) passed, 0 failed` (20:40:42Z), `back: 11 gate(s) passed, 0 failed` (20:41:25Z) and `again: 9 gate(s) passed, 0 failed` (20:42:31Z) - 56 GATE PASS lines in harness/logs/rh.log (13 + 16 + 7 + 11 + 9 by each step's time, X4's at 20:40:57Z among back's) and X4's own line in logs/rehearsal.log, no GATE FAIL line in either (the words occur once, in the verdict's own "no GATE FAIL line"); the load lines each read once, every sample 200 (m 16, s 94, b 117, f 211); the image phase as measured: IMAGE_BUILD_TIME c17aba6df8f6 docker build 25.4 s (the whole build step 34.6 s) with its requirements layer rebuilt, PIP_LAYER_SECONDS 19, and the rehearsal's own second build with the cache warm 0.4 s (never the act's expectation); release 4.3's r0 build 1.1 s; MIGRATE_SECONDS 4.3 s (applied: `Applying dictation.0007_choose_mode... OK`, that one migration); CODING_PAUSE_0 4.9 s; ACT_MINUTES 2 (image 25.4 s, converter 20.8 s, the pre-app reads 4.2 s, app 22.2 s, verify 0.5 s: 73 s on the test copy, rounded up); the back step, release 4.3 serving again: both containers Dictation's three settings and no speech or note mode, DICTATION_AFTER_BACK web and worker speech_mode disabled, note_mode disabled, no speech engine, no note writer (20:41:24Z), the new dictation d2's choose_mode 'doctor' from the database default, GET /dictation/ 200, release 4.4's client build 409 and the batch's documents 200 needs_date with release 4.3's build; `all automated steps ran: nothing by hand` (20:42:31Z); the teardown exit 0 at 20:43:01Z (its six containers and its network removed; the images kept, cpt-r44-test:c17aba6df8f6 item 8's DRY_IMAGE); /home/claude/cpt-r44-20261214/rehearsal-1/RESULT.md (sha256 6e8734aa31535fd8, written 20:43:15Z by the lead from the two logs: selftest, all and teardown exit 0 each), logs/rehearsal.log sha256 aa2dec3f17c84be1, harness/logs/rh.log sha256 97f8c512eea4d28d, the console /home/claude/cpt-r44-20261214/lead/rehearsal-all-c17aba6df.out sha256 5b36184c70e8d4df; run with rehearsal_r44.sh 6dbdbc67ae6310a0 and rehearsal_harness_r44.py b3c42d60427723b4, the same before it (repair 1's final list, 20:32:29Z), after it (repair 2's orig/, 21:16Z) and in the package now; D925
- PAID_CHECKS_RESULT: lane B's paid validation (D901: 26 table notes, every checker read READ) at B6m's head eb327372c -
  B6n and B6o made no paid call (D903, D910; B6o's greens a free replay of D901's 26 stored answers, D907) - carried to
  the revision (the paid carry at the revision, read by the lead at 2026-12-14T20:47:49Z (/home/claude/cpt-r44-20261214/lead/fill/reads/paid-carry-20261214T204749Z.txt, sha256 9dd930376c413d2c) and again at this fill: git diff --stat eb327372c2b9bf54d8c8735ac9fef3a5cecbfe84 c17aba6df8f6cb000905fe653a52712f26155627 over the paid run's send paths - cpt-studio/dictation/note/pick.py, labels.py, stage.py, request.py, prompt.py, schema.py and cpt-studio/dictation/jobs.py - is labels.py +200 -31 and stage.py +28 -3 (2 files changed, 228 insertions(+), 34 deletions(-)); git log eb327372c..c17aba6df over the same files names exactly 83d706f2c6266b663793beffc2a87592d3fc3d18 (B6n, step 2: D899 N4-N6) and dc2b1a0dda3c6050aaa9e8e745624e53671081bc (B6o, step 2: D906 O3, D903 (3) O4, D908 O6 (ii)), no commit beyond these two; pick.py, request.py, prompt.py, schema.py and jobs.py unchanged since the paid run - JUDGED by the lead under PAID-CHECKS.md, D921 (DECISIONS.md line 25776), word for word: "B6n's and B6o's labels.py/stage.py changes change no prompt and no model of any paid read; they change read ACCOUNTING in failure paths (an attempt that sent nothing is not counted and is retried once; a re-send said from what its send returned; the re-queue's reserve) - in a normal note the reads per note are D901's. Rounds 16-18's gate lenses attacked exactly these and found nothing past the $3 ceiling. And the live walk on the made-up smoke doctor IS a paid end-to-end run of the final code, measured and recorded. So NO separate paid re-measure before the act; PAID_CARRY_CHECK will name both commits and this judgment." - standing at D925 (line 25801) on the read above: no re-measure: every commit since that head on the paid run's send paths, named and judged); lane
  B's ledger PAID-CHECKS.md's.
- HELD_CHECK_RESULT: held_check_r44.sh acd18b7a8ebac82dabc9abef711826876e53506d c17aba6df8f6cb000905fe653a52712f26155627 at 2026-12-14T20:47:34Z (HELD_TREE /opt/meddoc-pro/.worktrees/dict-tables-auto-20261208; held_check_r44.sh dc4494ff2c548b80, the version that ran and the package's now; its output /home/claude/cpt-r44-20261214/lead/fill/reads/held-check-20261214T204734Z.out, sha256 35395cee4ba92b08), exit 0 (D925), its last line `possibly held: 4`: first-parent merges #1570, #1574, #1571 and #1572; 46 runtime files (45 under cpt-studio/); the positive control deploy-prod.sh named by 73 files; 51 declarations and reports naming a runtime file of the range, 47 of them with every named revision an ancestor of the running revision (release 4.3's own declaration 8 of 8); READ IT docs/foundation/mutations/20261129-quillmd-front-page.md, and READ IT 20261130-, 20261202- and 20261205-cpt-studio-db-swap-restore.md (each names no full revision, so ancestry cannot judge it) - JUDGED NOT HELD by the lead, D925 (DECISIONS.md line 25801), word for word: "'possibly held: 4' = the four READ IT lines release 4.3 judged: 20261129-quillmd-front-page.md and the 20261130-, 20261202-, 20261205-cpt-studio-db-swap-restore.md - JUDGED NOT HELD for 4.3's reasons, which still hold: the installer's only change since 4.3 is ROUTE_WORDS gaining 'choose-type' (git diff acd18b7a8eba c17aba6df -- ops/install.py: +3/-1, saved; 0 lines naming QUILLMD_VHOST, db_cgroup_problems or swap); every other declaration's named revisions are ancestors (4.3's own 8 of 8)." - release 4.3's reasons (its committed declaration's HELD_CHECK_RESULT): the front page's act installs the QuillMD front page's own host nginx file and names cpt-studio/ops/install.py only as a file read for its draft and as the source of QUILLMD_VHOST_AFTER, a vhost it never writes; the three swap restores are executed acts setting cpt-studio-db's swap limit back to memory.swap.max 0, naming install.py's db_cgroup_problems as the rule they restore - an effect this act requires, read first at item 8; re-read at this fill: install.py +3 -1 (the saved diff /home/claude/cpt-r44-20261214/lead/fill/reads/install-py-diff-r43-to-c17aba6df-20261214T204734Z.txt, sha256 e9499a3020cf4196: ROUTE_WORDS alone), 0 changed lines naming QUILLMD_VHOST, db_cgroup or swap, and the four files unchanged in the range; each READ IT line judged here, by name; its last line's "possibly held" counts the READ IT lines
- MAIN_DIFF (reading 1): main_diff_r44.sh /opt/meddoc-pro/.worktrees/dict-tables-auto-20261208 c17aba6df8f6cb000905fe653a52712f26155627 origin/main --fetch at 2026-12-15T01:01:46Z (fetch rc 0; origin/main c17aba6df8f6cb000905fe653a52712f26155627 - main is the revision itself), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r44-20261214/release/act/main-diff-r44-20261215T010146Z.console, sha256 cb1f417c61bbe8d5)
- OWNER_TOLD: 2026-12-14T22:55:22Z, 2026-12-14T23:33:14Z, 2026-12-15T00:26:01Z and 2026-12-15T00:27:20Z - four told messages, each one message and the last of its turn (its line's stop_reason end_turn, no assistant record after it before the next user record; RUNBOOK-r44.md item 5; D929, D930), the second moving the window and keeping the first's other content (its words: "Everything else in my earlier message stands: what installs, the one-time page reload, the costs, and the limits if I ever have to switch back."), in session b2984a7a-23d8-4d4d-b0d7-db36c615c053's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/b2984a7a-23d8-4d4d-b0d7-db36c615c053.jsonl: the first, line 145483, the assistant message uuid ab35ce23-e1a1-476e-9c46-fc779259225b at 2026-12-14T22:55:22.823Z, 2907 characters (2915 bytes as UTF-8), sha256 480f3f5361da9ddd06c78e7f4fb82da5e526c615d935f6fe833f80e71dc2cfa0 (what installs, the stay-off from 18:00 Pacific (02:00 UTC) and the window 04:00 to 05:30 UTC as first told, about 2 minutes with the site online, the one reload, the money, the switch-back's limits, nothing needed from him); the second, line 145600, the assistant message uuid cca70605-1d37-415f-a11c-f531f28f0674 at 2026-12-14T23:33:14.708Z, 1187 characters (1191 bytes as UTF-8), sha256 fac13328c37532027af8f22f76474430f4255dc41c160dee7b5911d1aa4ce443 (the stay-off and the window moved earlier: STAY_OFF_FROM and WINDOW are its words); the third, line 146217, the assistant message uuid 4b1d9cac-1a8c-40d8-8eb8-f7fe3d728924 at 2026-12-15T00:26:01.830Z, 726 characters (730 bytes as UTF-8), sha256 6ae3328bc49ff35912e2c989ebdea79f5263024af68f5b006be4965d0b39734f (limit 1's 'Write it again first sets the written draft aside', with the window, the stay-off and about 2 minutes with the site online restated); the fourth, line 146280, the assistant message uuid 9dc5b5d3-29cf-49ca-b3ef-780602662d01 at 2026-12-15T00:27:20.740Z, 886 characters (888 bytes as UTF-8), sha256 a34b12c68b5d1eabcbfaf7d69dabc0efb1b263fbe0d306b568868c9503844456 (limit 2: an unknown coding run refuses the switch-back until his reconcile on admin.quillmd.com; limit 3: an unknown type read or table check settled by release 4.3's reconcile; row 6: a 4.4 page left at 'Choose the note type' reads Dictation as switched off) - the third and fourth tell the limits the first two had not said (the lead's D931); each length and sha256 computed at this fill over the message's text blocks, as release 4.3's declaration did (its told line 111984 recomputed first as the control: 2663 characters, 2669 bytes, sha256 e47bc156ef320dc0, its declaration's figures)
- OWNER_REPLY: two messages from the owner since the first told message, word for word: 2026-12-14T23:13:14Z "ok what shouldi do now?" (line 145485, uuid c3aa1e73-c9a4-4f18-b09e-9c216422b9c3, 23:13:14.791Z; answered in its turn, line 145492 at 23:13:26Z: nothing for now, stay off from the stay-off time) and 2026-12-14T23:32:01Z "no rush make sure install at the time no one is using so make sure ur not waiting for wasting time for nothing" (line 145571, uuid 9a670228-84cd-4f44-82a6-02e0a9ee6d52, 23:32:01.249Z; the lead's reading, D930 line 25825: "install when nobody uses CPT Studio, and do not idle waiting when there is no reason to" - the window moved earlier on it and was told again in the second told message) - each the transcript's record of origin human; none since the second told message up to this fill's read (2026-12-14T23:55:43Z, the transcript at 145789 lines: after line 145600 only a task notification, no message of his); the lead adds any later one before the commit

## Baseline (read-only, `2026-12-15T01:00:27Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r44.sh are binding)

baseline_r44.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r44.sh, baseline_diff_r44.sh and
post_check_r44.sh hold the declared baseline file to this block byte for byte):

    read_at 2026-12-15T01:00:27Z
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
    login_attempts 226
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
    last_audit export.created 2026-12-06T01:45:23Z 774904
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
    r1_table studio_accessrecord 826
    r1_table studio_accessrecordrepeat 31
    r1_table studio_securityevent 21136
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 0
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
    table_rows studio_accessrecord 826
    table_bytes studio_encounter 286720
    table_bytes studio_providerrun 16719872
    table_bytes studio_codinground 2121728
    table_bytes studio_accessrecord 1122304
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-14T19:13:25Z
    last_maintenance_weekly 2026-12-09T19:05:17Z
    web_db_connections 4
    web_db_connection_ages 3076,2559,2407,1920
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
    r42_security_events dictation.sweep 21077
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
    r44_column dictation_dictation.choose_mode absent
    r44_choose_mode_not_doctor absent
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
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r44.sh holds it before app
and post_check_r44.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:c17aba6df8f6; converter
  replaces release 4.3's converter with the revision's image.
- app: the migrate applies dictation 0007_choose_mode - the four rows below, and nothing else of the database moves (no
  table, content type, permission, index or beat row; the stored states recomputed, none changed); the containers web and
  worker replaced 9151 -> 9150; quillmd-cpt's upstream to 9150 (STAGE_9150); release 4.3's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and its reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

Four rows, release 4.4's one migration (INSTALL-DELTA rows 1 and 3), each as baseline_r44.sh prints it, its value before
app and after (RUNBOOK-r44.md item 10's awk reads exactly these four into EXPECTED):

    r42_migrations dictation 6 7
    r42_migration_last dictation 0006_link 0007_choose_mode
    r44_column dictation_dictation.choose_mode absent varchar(10)/not-null/'doctor'::character_varying
    r44_choose_mode_not_doctor absent 0

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r44.py's list, which pre_app_r44.sh,
baseline_diff_r44.sh and post_check_r44.sh all carry - are not compared by number; two more are post_check_r44.sh's
alone: r4_table studio_billingaccount (judged there: 0 with billing off) and dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r44.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r44.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r44.py
before app and post_check_r44.sh after it take it as a count that may only fall (a rise DIFFERS). Every other row of the
reading is unchanged - release 4.2's dictation rows (content types 17, permissions 68, the indexes as read: no model or
index added), release 4.3's other five bulk rows (counts its use left, compared exactly) and release 4.4's 22 count rows
(all 0) among them - and the clinical counts -
encounters, documents, rounds, runs, answers, members, accounts, dictations - identical.

## After the install: the live check (ordinary use, not a phase)

After post_check_r44.sh ends `post-check exit 0`: `live_check_r44.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.3's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk) and
release 4.4's: /api/session with release 4.3's client header (customer-2026-12-10) 409 client_outdated and with the
revision's (customer-2026-12-09) 200; the shell naming the revision's hashed app.js, and the revision's hashed dictation.js
and dictation.css read by their URLs - HEAD, signed out: no page the agent may open names them (dictation.js d2172de65400, dictation.css d2ca17397915 and app.js b3fefa6cc76a - /static/dictation/dictation.d2172de65400.js, /static/dictation/dictation.d2ca17397915.css and /static/studio/app.b3fefa6cc76a.js: md5, first 12, of each file at the revision (whitenoise's CompressedManifestStaticFilesStorage; no url(), import or source map in them to rewrite), release_r44.json static_hashes' candidate values and DELTAS-r44.md's candidate block) - each
200 and immutable. The new route `POST /api/dictations/<uuid>/choose-type` is never sent to live (release 4.3's design:
the live check sends no POST but the agent's own sign-in and sign-out); its gate - unknown to a visitor signed out and to
the automated agent, as Dictation's other routes - is proved by the suite alone (tests/test_dictation_switch.py: every
route of dictation/urls.py walked for a visitor signed out and for the agent; tests/test_route_coverage.py: a member
act, no PHI; tests/test_dictation_api.py ChooseTypeTests). access_report_r44.sh's template only labels the route's
access-log lines, and the live walk exercises the smoke doctor's own permitted use when Auto asks him to choose: neither
proves the gate. Then the live walk on
the made-up smoke doctor
(ordinary use after the act, the lead's: an Auto dictation and a table note, its paid reads within D901's figures) -
never a real doctor's visit (AGENTS.md: production verification).

## The access log, the hour before against the hour after

access_report_r44.sh at S3 + 1 h: by route template, `POST /api/dictations/{id}/choose-type` as its own template beside
Dictation's others; any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones and the four declared; release 4.2's dictation tables and their rows (but the declared column
dictation_dictation.choose_mode, added with its database default 'doctor' in every row) and the five practices' switches; release 4.3's bulk rows; the speech key's copy and the coder's copy (unread, unrotated);
nginx's quillmd vhost and every co-tenant; the database container; release 4.3's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; PRE-APP PASS before app (one migration
pending, release 4.3's pair on 9151, release 4.4's rows absent or 0); verify ok; post-check exit 0 (the four declared rows
moved exactly, release 4.4's 22 count rows 0); live check exit 0; the access report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.3's pair serves throughout; the new converter speaks the converter's protocol).
- From app on: `act_r44.sh switch-back` to release 4.3's pair (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r44.sh
  and a recorded decision; quillmd-cpt back to STAGE_9151. The migration is not undone: the column stays, and release 4.3's
  own inserts get 'doctor' from the database default (INSTALL-DELTA row 4). Its limits, told to the owner before the commit:
  1. release 4.3's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer - the rehearsal's back step reads both) -
     Dictation Studio shows, nothing is transcribed or written, until a forward install; Try again and Write it again
     fail unavailable with nothing sent (Write it again first sets the written draft aside);
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); release 4.3 runs the date stage, so a batch waiting for its date never refuses it;
  3. release 4.4's Dictation data, which release 4.3 reads otherwise - no wrong note in any case - listed by
     switchback_read_r44.sh: a table note's draft reads unreadable ('template': release 4.3 cannot load vein.duplex@3),
     and the draft of a note without a table whose claim changed that holds an act of his stored under the claim kind
     ('claimed') reads unreadable ('replay'), neither ever signed (row 16); a pick_type or check_table job ends failed in
     release 4.3's loop, nothing reserved or sent, and an unknown run of either is settled by release 4.3's operator
     (row 17); an Auto dictation at "Choose the note type" stays there - Write it again and Try again refused until
     discarded -, a queued type read fails and leaves it writing until discarded, one confirmed after the switch-back
     fails unavailable (row 18); an Auto dictation whose note was already written in its stored type, holding no act of
     his stored under the claim kind, is reviewed and signed in that type in release 4.3, without the Auto banner and
     without the Sign box naming the type (row 18 (e)), but one whose type was stored and whose note was not yet written
     fails unavailable with nothing sent, and Try again and Write it again fail the same way until a forward install -
     release 4.3's restarted pair has no note writer (limit 1; row 18 (e)'s writing was proved on release 4.2's code,
     which had one); release 4.3's Activity shows the new audit kinds by their raw names (row 19); a release 4.4 page
     left at "Choose the note type" meets release 4.3's 404 for the route it lacks and reads it as Dictation switched
     off (row 6).
- An app that did not end exit 0: rollback-app by hand through the door, the database judged row by row first.

## Known limits

- Auto mode and the table sections have no switch: every practice with Dictation on has them once release 4.4 serves.
- The switch-back's limits above (INSTALL-DELTA rows 4, 6, 16 to 19): rows 16 and 17 proved by lane B's probe pair
  against release 4.3's code and tests/test_dictation_note_switch_back.py; row 18 on release 4.2's dictation server code,
  which had a note writer - so its (e) wrote the note, which the switch-back's pair cannot (limit 3: release 4.3's write
  stage with no writer); row 19 read in release 4.3's console; on the test copy, the rehearsal's back step read limit 1
  (both modes disabled, no note writer, Dictation Studio shown), row 4's 'doctor' and row 6's 409 - never on the live
  host, and no release 4.4 Dictation data was switched back on the test copy.
- The paid figures are lane B's (D901: 26 made-up notes); no real doctor's dictation was paid-checked.
- Release 4.3's own limits stand (its act report's Follow-ups).

## What is not claimed

- That Auto mode and the table checker work on a real doctor's words: the live walk is the made-up smoke doctor's; the
  paid evidence is lane B's made-up notes.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so.

## Stop conditions

Release 4.3's, in release 4.4's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act
under this declaration (After a PRE-APP STOP); an UNEXPECTED line or any exit but 0 in the post-check or the live check
keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the new web in its first hour but /health/ is STOP AND
JUDGE; an objection of the owner's to a told item stops the act before the next phase up to app (after app, the lead
decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge.

## The window

STAY_OFF_FROM Tuesday 2026-12-15 01:00Z (Monday 14 December 17:00 Pacific, PST), until the owner is told the install finished - told in the second told message (line 145600) as "Please stay off CPT Studio from 17:00 Pacific (01:00 UTC) until I tell you it's finished. That includes you and everyone in the practice." (its bold marks aside), its day that message's window line's, Monday Dec 14 Pacific and Tuesday Dec 15 UTC; moved from the first told message's "from 18:00 Pacific (02:00 UTC)" by D930; item 8's reading no sooner; WINDOW Tuesday 2026-12-15 02:00Z to 03:30Z (Monday 14 December 18:00 to 19:30 Pacific, PST) - told in the second told message (line 145600) as "Monday Dec 14, 18:00–19:30 Pacific, which is Tuesday Dec 15, 02:00–03:30 UTC." (its bold marks aside); moved from the first told message's "Monday Dec 14, 20:00–21:30 Pacific, which is Tuesday Dec 15, 04:00–05:30 UTC" by D930 (about 2 minutes, the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-14T19:13:25Z and last_maintenance_weekly 2026-12-09T19:05:17Z (baseline_r44.sh's read-only reading before the told message, read_at 2026-12-14T22:54:48Z: /home/claude/cpt-r44-20261214/lead/baseline-r44-before-told-20261214T225448Z.txt lines 290 and 291, sha256 4b3dd366cef38e5c, its stderr file empty; read again at item 8): the last daily 5 h 46 min before the stay-off and 6 h 46 min before the window opens, the next daily about Tuesday 2026-12-15T19:13Z, 15 h 43 min after the window's end; the next weekly about Wednesday 2026-12-16T19:05Z, 39 h 35 min after it (D929, D930); the owner told at 2026-12-14T22:55:22Z, 2026-12-14T23:33:14Z, 2026-12-15T00:26:01Z and 2026-12-15T00:27:20Z - four told messages, each one message and the last of its turn (its line's stop_reason end_turn, no assistant record after it before the next user record; RUNBOOK-r44.md item 5; D929, D930), the second moving the window and keeping the first's other content (its words: "Everything else in my earlier message stands: what installs, the one-time page reload, the costs, and the limits if I ever have to switch back."), in session b2984a7a-23d8-4d4d-b0d7-db36c615c053's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/b2984a7a-23d8-4d4d-b0d7-db36c615c053.jsonl: the first, line 145483, the assistant message uuid ab35ce23-e1a1-476e-9c46-fc779259225b at 2026-12-14T22:55:22.823Z, 2907 characters (2915 bytes as UTF-8), sha256 480f3f5361da9ddd06c78e7f4fb82da5e526c615d935f6fe833f80e71dc2cfa0 (what installs, the stay-off from 18:00 Pacific (02:00 UTC) and the window 04:00 to 05:30 UTC as first told, about 2 minutes with the site online, the one reload, the money, the switch-back's limits, nothing needed from him); the second, line 145600, the assistant message uuid cca70605-1d37-415f-a11c-f531f28f0674 at 2026-12-14T23:33:14.708Z, 1187 characters (1191 bytes as UTF-8), sha256 fac13328c37532027af8f22f76474430f4255dc41c160dee7b5911d1aa4ce443 (the stay-off and the window moved earlier: STAY_OFF_FROM and WINDOW are its words); the third, line 146217, the assistant message uuid 4b1d9cac-1a8c-40d8-8eb8-f7fe3d728924 at 2026-12-15T00:26:01.830Z, 726 characters (730 bytes as UTF-8), sha256 6ae3328bc49ff35912e2c989ebdea79f5263024af68f5b006be4965d0b39734f (limit 1's 'Write it again first sets the written draft aside', with the window, the stay-off and about 2 minutes with the site online restated); the fourth, line 146280, the assistant message uuid 9dc5b5d3-29cf-49ca-b3ef-780602662d01 at 2026-12-15T00:27:20.740Z, 886 characters (888 bytes as UTF-8), sha256 a34b12c68b5d1eabcbfaf7d69dabc0efb1b263fbe0d306b568868c9503844456 (limit 2: an unknown coding run refuses the switch-back until his reconcile on admin.quillmd.com; limit 3: an unknown type read or table check settled by release 4.3's reconcile; row 6: a 4.4 page left at 'Choose the note type' reads Dictation as switched off) - the third and fourth tell the limits the first two had not said (the lead's D931); each length and sha256 computed at this fill over the message's text blocks, as release 4.3's declaration did (its told line 111984 recomputed first as the control: 2663 characters, 2669 bytes, sha256 e47bc156ef320dc0, its declaration's figures); no changing phase up to app starts after the
window's end.
