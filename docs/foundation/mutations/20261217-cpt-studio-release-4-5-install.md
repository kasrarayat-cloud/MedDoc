# Prospective declaration: CPT Studio release 4.5 (c17aba6df8f6 to 24edd02775c0), Dictation's table cells trimmed with their values bold where the writer and the table check agree (PR #1578), and CPT Studio's page warnings (PR B) - blue/green over release 4.4 with the site kept online: one migration (a nullable column with no default), no secret, no nginx change, billing off, Dictation as release 4.4 left it

<!-- DRAFT. It becomes docs/foundation/mutations/20261217-cpt-studio-release-4-5-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's: AGENTS.md, the three directories). Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says
who fills it and from what read); act_r45.sh refuses the committed declaration while one is left. The binding lines
below - the revision, the pair this act replaces, the act checkout in parentheses, the package as run, the feature,
billing and payment lines (no approval line: billing is off), the three Dictation lines (and NO access line: release 4.5
runs no access act), the stages, the Baseline block, the database container's line below it and the deltas table (FOUR
rows: release 4.5's one migration and its column) - are read by act_r45.sh, pre_app_r45.sh, baseline_diff_r45.sh,
post_check_r45.sh and live_check_r45.py in exactly these forms. Written from release 4.4's committed declaration
(docs/foundation/mutations/20261215-cpt-studio-release-4-4-install.md); the draft's own consistency is held by
tests/t_docs_r45.py and tests/t_decl_r45.py. The revision is PR B's merge commit, to which repoint_r45.py moved this
package on 2026-12-17 (REPOINT-RECORD-20261217T004613Z.md; REPOINT-r45.md): the revision's two placeholders are filled
from it (PLACEHOLDERS.md). -->

Authority: the lead's D993 (release 4.5's plan: two PRs, one install), D997 (release 4.5's rulings recorded,
docs/foundation/rulings/2026-12-16-cpt-studio-release-4-5.md, and PR #1578 opened), D998 (the page warnings' final
repair, head a15c86c15; main merged in, D1002, and two test-only commits, D1003 and D1009: the final head b448957b0),
D999 and D1000 (this package and its install delta), D934 (release 4.4 installed and live) and D458 (no questions: decide,
do, record; money, keys and deletion of data stay the owner's). Standing authority (AGENTS.md: build, prove, ship,
record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4.4's installed revision to the revision)

`c17aba6df8f6cb000905fe653a52712f26155627..24edd02775c02c43e18213b54cd3c2068e6f3718`: 130 files changed, 12467 insertions(+), 551 deletions(-) (git diff --shortstat with the four credential classes excluded - derive/evidence_r45.sh's exclusions, the mechanism controlled: one exclusion more, of **/*.md, reads 122 files - read at this fill); first-parent merges #1579 (24edd0277, feat/r45-cpt-page-warn-20261216, PR B: the page warnings with main merged in - 60 files, +5929 -136, all under cpt-studio/), #1578 (b6f4517ab, feat/r45-dict-cells-20261216: Dictation's table cells - 79 files, +5472 -416, 77 under cpt-studio/ and 2 under docs/: docs/foundation/RULINGS.md +1 and docs/foundation/rulings/2026-12-16-cpt-studio-release-4-5.md +63), #1577 (95af0bf90, docs/cpt-r44-walk-addendum-20261215: 1 file, +43), #1576 (b0a55f6cb, docs/cpt-r44-act-report-20261215: 1 file, +322) and #1575 (01276f603, docs/cpt-r44-declaration-20261215: 1 file, +702) - five, newest first, and no other first-parent commit; #1575, #1576 and #1577 docs only - docs/foundation/mutations/20261215-cpt-studio-release-4-4-install.md (+702) and docs/deploy-reports/20261215-cpt-studio-c17aba6d-release-4-4-install-and-live-check.md (+322, then +43); the range under cpt-studio/ 126 files (+11336 -551), outside it 4 files, all under docs/ (+1131); cpt-studio/deploy/ (the Dockerfile and the nginx templates among it), requirements.txt, requirements-dev.txt and ops/install.py unchanged (git diff --quiet, rc 0 each); requirements.in +3 -1, comment lines alone (its pypdf==6.21.4 pin unchanged); the studio migrations 31 -> 32, the one added cpt-studio/studio/migrations/0032_codinground_page_facts.py (AddField model_name='codinground', name='page_facts', field=models.JSONField(blank=True, null=True), depending on 0031_codinground_specialty_check - no default, no database default, no index), dictation 7 -> 7 (0007_choose_mode); cpt-studio/studio/client_contract.py's build customer-2026-12-09 -> customer-2026-12-16; the four hashed static names of STATIC_HASHES (md5 at both revisions, read at this fill); DELTAS-r45.md (sha256 364efdb11895f626) re-read at the revision: its candidate block names 24edd02775c02c43e18213b54cd3c2068e6f3718, the same 130 files, +12467 -551, the one image input cpt-studio/requirements.in and the same hashed names; release_r45.json (sha256 a697aef08a1e0eb1, repoint_r45.py's --final derivation at the revision, held byte for byte by tests/t_lists_r45.py at the revision in PACKAGE_TESTS_RESULT's run): new_tables, route_words_added, dictation_routes_added, new_audit_events, new_job_kinds, new_run_purposes, new_states, new_templates and installer_changed empty, settings_env_names equal, stage_kinds code and date at both - written from DELTAS-r45.md and `git diff --shortstat c17aba6df8f6... <rev>` at the revision
(DIFF_STAT), its first-parent merges since release 4.4 named (DIFF_MERGES: the three docs merges #1575, #1576 and #1577 -
release 4.4's declaration, act report and walk addendum, outside cpt-studio/, the door and the co-tenant check, so
nothing of them is built or installed by this act -, PR #1578, Dictation's table cells, and PR B, the page warnings with
main merged in: ONE declaration for both changes); the deploy diff none (deploy/ unchanged since release 4.4:
INSTALL-DELTA row 19); ONE migration, studio 0032_codinground_page_facts (AddField CodingRound.page_facts, JSONField,
null=True, blank=True, no default and no database default; dictation stays 0007); requirements.txt, requirements-dev.txt,
the Dockerfile and the installer byte-identical to release 4.4's (requirements.in by comment lines alone); the client
build `customer-2026-12-09` -> `customer-2026-12-16`; no route, setting, job kind, audit kind or run purpose added; the
worker's stage kinds unchanged (`code, date`).

Revision to install: `24edd02775c02c43e18213b54cd3c2068e6f3718`, PR B's merge commit on main (the page warnings, feat/r45-cpt-page-warn-20261216,
at the final head b448957b0581a70e801309dfa1c9d1410a48be1f - its head a15c86c15 with main merged in (9d5e0f386, tree
75a92c32e504, which carries PR #1578's merge) and two test-only commits, 3d874c800 and b448957b0 - its tree
the final head's on the install paths: REPOINT-r45.md). Release 4.4's installed revision, the pair this act replaces:
`c17aba6df8f6cb000905fe653a52712f26155627` (installed 2026-12-15, D934: image cpt-studio:c17aba6df8f6 =
sha256:2fa1fba526a0c050a98a6501a28104be006139fb48083bf97a899a01fa8812c4, its web on 127.0.0.1:9150 behind STAGE_9150;
read before app by pre_app_r45.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9150; anything
else a PRE-APP STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r45-act-20261217), every phase through /home/claude/cpt-r45-20261216/release/act_r45.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261217-cpt-studio-release-4-5-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 24edd02775c02c43e18213b54cd3c2068e6f3718 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r45.sh, and no other RULED_ACT_* variable.

The package as run (sha256, first 16; act_r45.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - post_check_r45.sh its
own four, a difference a bound stop): act_r45.sh ef5bae211bfad826, pre_app_r45.sh f6ce065960f29b77, post_check_r45.sh
94db8827a8b5f8c4, baseline_r45.sh 2c972a0bc146e0a0, baseline_compare_r45.py 200ed60d952ec55e,
baseline_diff_r45.sh 3543ea3afba683cf, live_check_r45.py bb4d9f51ef93b9dc, access_report_r45.sh 8de438dea9c882c5,
and the reads made around the act, held_check_r45.sh c08515a68366ea32, main_diff_r45.sh 6837cb015e2b8e27 and
switchback_read_r45.sh ebd864a5ffd8aec6; release 4.4's baseline_r44.sh 73f3ca74c77cd84a, unchanged, run by
baseline_r45.sh only at its full sha256 (and the chain under it, each at its own pin).

Only that paragraph binds the package: act_r45.sh and post_check_r45.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing. The
agent's flat file the live check reads is made by release 4.4's own script, run by its path and unchanged (RUNBOOK-r45.md
item 6): it stands in no binding paragraph of release 4.5 and is never hashed by this package (the lead's D999).

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on`.
(The revision's installer's six literals, release 4.4's: release_r45.json six_settings; AUTO_ANSWER off, so no D-F-45 line.
No setting, environment name or installer argument switches the page check or the trimmed and bold Dictation cells:
INSTALL-DELTA row 5.)

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.
(Billing stays off - live runs it off since release 4.1; turning it on is class (d), the owner's, a package of its own.
No grant is approved.)

Dictation at install: `live`.
Dictation settings at install: `CPT_STUDIO_DICTATION=on CPT_STUDIO_DICTATION_PRINT_TIME_ZONE=America/Los_Angeles CPT_STUDIO_DICTATION_VENDOR_DELETE=hold`.
Dictation modes at install: `--speech-mode live --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md`.
(Release 4.2's three lines, kept by releases 4.3 and 4.4 and unchanged here: app's line names both modes live again, so
the restarted pair keeps Dictation as it is. No "Dictation access at install:" line - release 4.2's act switched the five
practices on, D768, and release 4.5 runs no access act; act_r45.sh and post_check_r45.sh refuse such a line.)

The stages: STAGE_9151
`994705fe8e61d59c0130b9e53d405005666dd03ec7c74776a04628162b8149ab` and STAGE_9150 `5939fd71656a623abe2c8a126a9a7dad8342c575bd65ef607110182587932d7b` (the revision's HTTPS template rendered for each port by its
installer's own render - byte-identical to release 4.4's, 994705fe8e61... and 5939fd71656a..., deploy/ unchanged since
release 4.4; quillmd-cpt holds STAGE_9150 before app, written by release 4.4's app, D934; app's S3 writes STAGE_9151).

## The phases, in order (act_r45.sh; each a ruled act through the door, its receipt read before the next)

1. `preflight` - read-only: the host, the co-tenants, the serving pair (release 4.4's on 9150).
2. `image` - the revision's image `cpt-studio:24edd02775c0`, built as the installer builds it, on baseline_diff_r45.sh's
   BASELINE PASS at most 900 s old. Its requirements.txt is release 4.4's, so its requirements (pip) layer is a cache hit
   only if the layer release 4.4's act built from the installer's own context survived on the host; otherwise the phase
   re-runs the requirements layer - pip install against PyPI, about 19 s, PIP_LAYER_SECONDS. The rehearsal's own build
   never warms it for the act: the rehearsal extracts its context under umask 077 (requirements.txt 0600), the installer
   with tarfile filter='data' (0644), and BuildKit's COPY cache key includes the mode.
3. `converter` - the revision's converter (sealed, no network), replacing release 4.4's.
4. `preflight` again (`TAG=before-app`) - the pre-app reading follows it within 900 s.
5. (pre_app_r45.sh, not a phase - PRE-APP PASS: exactly one migration pending, studio.0032_codinground_page_facts) then
   `app` - `--coding-mode live --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live
   --speech-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live
   --note-authorization-ref docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off`: migrate (studio
   0032_codinground_page_facts, judged safe by the installer: a nullable column with no database default - INSTALL-DELTA
   rows 2 and 4), the blue/green switch 9150 -> 9151, the stored states recomputed (none expected to change).
6. `verify` - read-only, holding app's availability gate.
No secrets, cert, https-vhost, access act, reference data, provisioning or billing-grant phase.

## What the owner and members see after the install

In CPT Studio, every practice, with no switch: a PDF or Word document whose pages cannot all be checked against its
words (a scan or photo, drawn text, hidden text under a picture, low resolution, a sideways page, form fields) shows
"Pages to check", and its PDF report a "Page checks" section; a code or diagnosis line carries a note when its quotes
could not be checked against the words the document shows - the coding service did not locate them in the file (on
older documents too; the note naming the flagged pages where it can), or every page it cited them from is flagged for
hidden text (often a scanner's layer behind a picture) - and no other line: a quote it did check stays without a note,
and a sideways or low-resolution page never makes a note on its own (studio/pagecheck.py line_note at the revision); a
PDF or Word document coded before the install says it was not checked ("coded before page checks") on its page and in
the review dialog, a PDF made of it prints nothing of the check while its round is release 4.4's, and its stored reports
are served as stored
(INSTALL-DELTA rows 7, 15 and 16). Coding is unchanged - the coder is sent the same request (row 10) - though a round may
wait up to 150 s + 45 s for its check while a bulk upload's date read runs (row 20). In Dictation Studio, every practice
with Dictation on (the five): a dictated cell or sentence loses its trailing , ; : . marks at its very end - a sentence
keeps its one period, and typed words are never trimmed (release 4.5's package review, R45-REV-8) -, a table value
printed bold where the writer's mark and the table checker agree, and a side row's opening words emphasised (rows 8, 11,
12 and 17). Every open page reloads once (client build customer-2026-12-16).

## Cost and time

- At install: no paid send (the act sends nothing; the live check reads, never writes a dictation or a document).
- After install, on the owner's Anthropic account, billing off: the page check sends nothing and costs nothing (it runs
  in the worker on the file's own bytes: INSTALL-DELTA rows 9 and 20); the coder's request is unchanged (row 10). A table
  note's writer request is larger by its marks (row 11): D989 measured, on 38 made-up documents ($19.112520), bold on
  521 of 542 value cells and about +$0.10 a table note on average with about one extra minute on a third of table notes
  (the writer's first answer came back empty more often and the text-form re-send recovered each), inside
  DICTATION_CEILING_USD; a line check finished under release 4.4 whose words the trim changes is made again at its next
  Sign - one small paid read (D990). The paid evidence, each claim held to its ledger by kind, is PAID-CHECKS.md's.
- ACT_MINUTES: 2 (the rehearsal of record's measured run at the revision, rounded up - REHEARSAL_RESULT -
  measured with the host's build cache WARM: the rehearsal builds on the act's own docker host. Release 4.5's
  requirements.txt and Dockerfile are release 4.4's, so the rehearsal's r1 pip layer is a cache hit - from an earlier
  build on the host, never from r0's build just before it, which was itself fully cached (release 4.5's package review,
  R45-REV-6; its focused re-review, R45-RR-5). The act's image phase re-runs the requirements (pip) layer unless
  the layer release 4.4's act built survived - pip install against PyPI, about 19 s: PIP_LAYER_SECONDS; that layer may
  have been pruned since. The rehearsal's own build never warms it for the act: the rehearsal extracts its context under
  umask 077 (requirements.txt 0600), the installer with tarfile filter='data' (0644), and BuildKit's COPY cache key
  includes the mode. So ACT_MINUTES is the rehearsal's ACT_MINUTES line - r1's build time, plus PIP_LAYER_SECONDS when
  r1's pip layer was cached, plus the converter, the pre-app reads, app and verify (R45-RR-5) - never the warm
  rebuild's).

## Measured before this declaration

- PACKAGE_TESTS_RESULT: `tests: 19 of 19 exited 0; checks: 1493 of 1493 passed; summary sha256 b75f0eeca8c8513a` - the last run of the package's tests at the revision, nothing beside it (repair B: the lead's D1027, DECISIONS.md line 26312): tests/run_tests.sh 24edd02775c02c43e18213b54cd3c2068e6f3718 /opt/meddoc-pro/.worktrees/r45-cpt-page-warn-20261216, 2026-12-17T05:04:20Z (the work folder's stamp) to 05:14:54Z (its summary /home/claude/cpt-r45-20261216/release/scratch/test-work-20261217T050420Z/summary.txt, sha256 b75f0eeca8c8513ae9c89f17fe5604dc88ac37b381d31ba909a35eb3666fad38; its console /home/claude/cpt-r45-20261216/release/scratch/repair45b-20261217T043441Z/logs/run_tests-record.log, sha256 6526600d29d359aa, ending in that summary line and `run_tests exit 0`): post_check 141, sim_act 235, rehearsal 252, baseline 39, pre_app 135, live_check 56, log_readers 39, decl 27, derive 98, lists 24, docs 93, act_refusals 37, pre_app_static 25, repoint 22, compare 67, baseline_diff 34, phase 12, syntax 140 and repoint_apply 17 checks, each test exit 0 and every check passed; the mutation batch of record at the revision (2026-12-17T01:37:13Z, its folder's stamp, to 02:45:53Z, its summary's time; D1021, line 26277), no act-bound script and no run_tests beside it (RUNBOOK-r45.md item 1's rule), though the first release-candidate chain ran during it (rc/chain-20261217T014958Z, 01:49:58Z to 01:55:39Z, its files' times; D1019): controls 19 of 19 passed, mutants 112 of 112 killed by their own check, each restored sha256-equal, every file of the package unchanged by the run (scratch/mutants-20261217T013713Z/summary.txt, sha256 a9b5d03fde9b4160); the later --only re-runs at the revision, never beside run_tests: 11 of 112 after the paid record (2026-12-17T03:40:48Z to 03:41:23Z: controls 5 of 5, 11 of 11 killed, each restored sha256-equal, the package unchanged; scratch/mutants-20261217T034048Z/summary.txt, sha256 50a1597e989d12a1; D1025, line 26299) and 42 of 113 after repair B - every mutant whose target or check repair B moved, the new D-TOLDHALF among them (2026-12-17T05:15:31Z to 05:31:54Z: controls 10 of 10, 42 of 42 killed, each restored sha256-equal, the package unchanged; scratch/mutants-20261217T051531Z/summary.txt, sha256 7639af0176adc5ce; D1027) - the other 71 standing on the batch of record (PACKAGE-NOTES.md, its repair B section); no file of the package outside scratch/ modified after 05:04:20Z but TESTS.md (05:32:26Z) and PACKAGE-NOTES.md (05:32:50Z) - documents on no row of the sha256 list, written after the runs, as PACKAGE-NOTES.md says - and act/main-diff-r45-20261217T061947Z.console (this fill's CANDIDATE_TREE reading); tests/t_docs_r45.py and tests/t_syntax_r45.py re-ran alone after TESTS.md was written (05:32:26Z), at 05:32:37Z and again at 05:32:49Z, each 93 of 93 and 140 of 140 (scratch/repair45b-20261217T043441Z/runs/after-docs.log and final-docs.log, byte-identical, sha256 4eba9861e449786f; after-syntax.log and final-syntax.log, sha256 2af7bcc64b5fb181) - PACKAGE-NOTES.md's file time, 05:32:50.66Z, is 0.36 s after the final t_docs log's last write (and 0.05 s after the final t_syntax log's), so no t_docs run is shown to have read PACKAGE-NOTES.md as it stands; all 62 files of PACKAGE-NOTES.md's sha256 list equal to it (read at this fill, 2026-12-17T06:18:59Z)
- CANDIDATE_TREE: main_diff_r45.sh /opt/meddoc-pro/.worktrees/r45-cpt-page-warn-20261216 24edd02775c02c43e18213b54cd3c2068e6f3718 24edd02775c02c43e18213b54cd3c2068e6f3718 at 2026-12-17T06:19:47Z: the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; exit 0; console /home/claude/cpt-r45-20261216/release/act/main-diff-r45-20261217T061947Z.console, sha256 85dfc4f858e3eb28; main_diff_r45.sh 6837cb015e2b8e27, its sha256 list row) - an identity by design: the candidate - act_r45.sh's CANDIDATE (its line 548), release_r45.json's candidate and derive_r45.py's HEAD - is since repoint_r45.py's move (REPOINT-RECORD-20261217T004613Z.md) the revision itself, PR #1579's merge commit on main, whose whole tree is the final head b448957b0's (7e73fda717cb2e9d9c42f73dfedf7f3da58197d4 at both, git rev-parse at this fill); a tree compared with itself proves nothing, so what proves this package's facts at the revision is its own test run there (PACKAGE_TESTS_RESULT); act_r45.sh refuses every phase on a revision whose cpt-studio/, door or co-tenant check differ from the candidate's (its lines 548 to 551)
- SUITE_RESULT: what ran - no full run at the revision's own tree was made, and none is claimed: (1) the full suite at 9d5e0f386d823da0d0280e3f1f1db7dafd156fe3, the page warnings' merge of main (tree 75a92c32e504cd64c45e25570ee8cc1fd73c4aff, M0's: D1002, DECISIONS.md line 26185; git rev-parse at this fill), a re-pointed copy of release 4.4's m_suite44.sh harness (D919's form, fresh databases; D1002, D1013), one run under the suite slot, the worktree's changes 0 at its start and its end (with ignored files 0), 2026-12-16T19:47:18Z to 2026-12-17T00:22:56Z (/home/claude/cpt-r45-20261216/suite/logs/suite.summary, sha256 6abe971bc9ed7d43): 1 Django, 19:47:18Z to 20:19:40Z - 257 modules, 8 workers, fresh databases, each exit 0 OK, Ran 5643 tests, skipped 3 (suite-django.summary, sha256 894415f7e0751043; tests.test_second_factor Ran 54 OK, no 'deadlock' line in its log); 2 the browser modules one at a time with Playwright, 20:19:40Z to 23:56:13Z - 12 modules, 11 OK and tests.test_dictation_page_browser FAILED (Ran 33, failures=3: t8, d792 and d800, its stale trailing-period pins - D1008, line 26215), none crashed by a transient (suite-browser.summary, sha256 ed23258b525c2394; BROWSER_GATE); 3 tests.test_web_process alone, 23:56:13Z to 23:57:37Z - Ran 36, OK; 4 ops serially as the CI script runs it, 23:57:37Z to 00:08:03Z - exit 0, Ran 1502, OK (skipped=2); 5 verification, 00:08:03Z to 00:08:05Z - exit 0, Ran 50, OK; 6 node, 00:08:05Z to 00:17:48Z - app.test.cjs 320 of 320, billing.test.cjs 105 of 105, dictation.test.cjs 258 of 258, bulk.test.cjs 428 of 428, test_walk.cjs with Playwright 177 of 177 and as CI runs it 121 passed of 135 (14 skipped), each exit 0; 7 the CI script's own checks, 00:17:48Z to 00:22:56Z - 19 PASS, 1 FAIL (ci-checks.summary, sha256 421680ce4585068a: manage.py check and makemigrations --check clean, identity (28) and release3 (400) PASS, release4 FAIL - its 40 tests OK but "Release 4's pin: tests.test_r4_scaffold.RestartHookTests did not run and pass": RestartHookTests and ConsoleSlotTests print no line ending '... ok', the page check's line naming PdfReadError (7 of them) written onto the test's own line - D1003, line 26191 -; require_ran over 272 logs 0 failed, the 13 ops modules, verification both ways, the walk both ways, pip_audit 'No known vulnerabilities found'); both failures reproduced alone on the same tree after the suite: r45fr1, tests.test_r4_scaffold Ran 40 OK with the same two classes lacking their '... ok' line (00:26:17Z to 00:26:51Z; suite/logs/rerun-r4scaffold.log, sha256 ab5d2f2681bc4329), and r45fr2, the three browser tests, Ran 3, FAILED (failures=3) (00:26:59Z to 00:31:20Z; suite/logs/rerun-page-browser-3.log, sha256 bf0f5dfb760d6cfa); (2) the final head b448957b0581a70e801309dfa1c9d1410a48be1f's tree is 7e73fda717cb2e9d9c42f73dfedf7f3da58197d4, the revision's (D1014, line 26245; git rev-parse at this fill), and it differs from 9d5e0f386's in exactly two test files (git diff --numstat 9d5e0f386 b448957b0, the credential classes excluded, at this fill; M0 to the revision the same two): cpt-studio/tests/test_r4_scaffold.py (8 0: 3d874c800, test-only, D1003) and cpt-studio/tests/test_dictation_page_browser.py (9 9: b448957b0, test-only, D1009); test_r4_scaffold re-run with that edit, uncommitted on 9d5e0f386 (its dj.sh header: status-lines 1) and committed as 3d874c800 (D1003) - r45t458, 2026-12-16T20:58:06Z to 20:58:43Z: Ran 40 OK, all 12 classes with a line ending '... ok', 0 PdfReadError lines (the CI pin's own test, by its regex, read at this fill: /home/claude/dictation-tables-auto-20261208/r45-build/logs/r4pin-after-r45t458.log, sha256 70499cf74c19faf2) - and in CI's full runs of PR #1579, cpt-studio 49903390153 on 3d874c800 and 49928911616 on b448957b0, each Django Ran 5748 OK (skipped=20), the CI script's 28, 400 and 40 (the release-4 pins), ops 1502 (skipped=29), verification 50, node pass 121 fail 0 (D1010, line 26223; D1014), and the merge commit's (CI_CITATION); test_dictation_page_browser's three changed tests re-run alone with Chromium (BROWSER_GATE's case: r45t459, r45t460) - its nine changed lines lie inside those three tests alone, of the module's 33 (ast over b448957b0's file, at this fill); (3) CI on PR #1579's head b448957b0 (CI 49928911687, cpt-studio 49928911616, secrets-scan 49928911778, each success in both views: D1014) and on the merge commit (CI_CITATION), whose runners skip every browser test; THE ARGUMENT, the lead's (release 4.3's D846 form): D1013 (line 26239), word for word: "Carry to the final head b448957b0 (its tree differs from 75a92c32e only in tests/test_r4_scaffold.py +8 and tests/test_dictation_page_browser.py 9+/9-, product code identical): test_r4_scaffold + the release-4 pin green at 3d874c800 locally (r45t458) and in CI's full run (49903390153); the three browser tests run to their END with Chromium on exactly b448957b0's content (r45t459 t8+d800 OK, r45t460 d792 OK - run on 3d874c800 with the uncommitted edit that became b448957b0, nothing edited between r45t460 and the commit); the module's other 30 tests passed here with identical code." and D1014 (line 26245): "PR #1579 MERGED: RELEASE 4.5's REVISION is 24edd02775c02c43e18213b54cd3c2068e6f3718 (00:44:43Z), tree 7e73fda717cb = the tested head b448957b0's"; the paths repoint_r45.py names as moved since M0 are exactly these two (REPOINT-RECORD-20261217T004613Z.md line 12: 2 paths, both tests, the others none), judged in D1014 (line 26248): "INSTALL-DELTA's judgement of the moved paths: both test-only, no install row moves"
- BROWSER_GATE: from the full suite at 9d5e0f386d823da0d0280e3f1f1db7dafd156fe3 (SUITE_RESULT), the run that made each: ops/test_walk.cjs with Playwright, ended 00:17:13Z, exit 0, `# tests 177 # pass 177 # fail 0 # cancelled 0 # skipped 0 # todo 0` (/home/claude/cpt-r45-20261216/suite/logs/suite-node-test_walk.cjs.log, sha256 1c0dcd4a26fadf81; as CI runs it, without Playwright, 121 passed of 135 with 14 skipped - CI's runners skip every browser test: suite-node-test_walk-ci.cjs.log, sha256 ef3c5bd776d561fd); the Chromium modules one at a time with Playwright in the suite's browser phase (suite/logs/suite-browser.summary, sha256 ed23258b525c2394), eleven OK: tests.test_lists 20:19:40Z to 20:23:23Z (Ran 64 tests in 208.444 s), tests.test_session_news to 20:23:52Z (5, 16.750 s), tests.test_dictation_walk to 20:26:39Z (3, 153.201 s), tests.test_ax_browser 22:36:08Z to 22:39:31Z (1, 189.145 s), tests.test_bulk_layout_browser to 22:45:33Z (1, 347.935 s), tests.test_d820_browser to 23:00:37Z (1, 891.845 s), tests.test_empty_box_browser to 23:32:48Z (1, 1917.056 s), tests.test_hold_browser to 23:35:08Z (1, 124.961 s), tests.test_redraw_browser to 23:44:13Z (1, 532.560 s), tests.test_room_browser to 23:53:16Z (1, 528.908 s) and tests.test_stall_browser to 23:56:13Z (1, 164.167 s) - none crashed by a transient, so none was re-run alone for one; and its one other case, never an OK line from the full suite: tests.test_dictation_page_browser, 20:26:39Z to 22:36:08Z, exit 1, Ran 33 tests in 7756.461 s, FAILED (failures=3) - t8, d792 and d800, the three stale trailing-period pins (D1008) (suite/logs/suite-tests.test_dictation_page_browser.log, sha256 b3a90c39264925e1); its alone re-run there, r45fr2 (2026-12-17T00:26:59Z to 00:31:20Z, head 9d5e0f386), the same three: Ran 3, FAILED (failures=3) (suite/logs/rerun-page-browser-3.log, sha256 bf0f5dfb760d6cfa); fixed test-only in the final head b448957b0 (cpt-studio/tests/test_dictation_page_browser.py 9 9; cpt-studio/tests/test_r4_scaffold.py 8 0 the other file its tree differs in: git diff --numstat 9d5e0f386 b448957b0, at this fill); its three tests then run alone to their end with Chromium, on 3d874c800 with one uncommitted edit (dj.sh's header: head 3d874c800aa0b4e486aa4f65bf8f0e82c8dcc2d1, status-lines 1) that became b448957b0, whose whole diff from 3d874c800 is that file, 9 9 (git diff --numstat, at this fill): r45t459, 2026-12-16T22:43:54Z to 22:56:18Z - t8 ok and d800 ok, d792 FAIL on its signed-line expectation (Ran 3, failures=1, exit 1), that line then fixed (D1009, line 26219) (/home/claude/dictation-tables-auto-20261208/r45-build/logs/browser3-r45t459.log, sha256 317ae3b37dbef84c); r45t460, 22:56:55Z to 23:01:13Z - d792 OK (Ran 1 test in 243.767 s, exit 0) (browser-d792-r45t460.log, sha256 b72765eb1105a034); nothing edited between r45t460 and the commit (the lead's D1013); its other 30 tests passed in the suite at 9d5e0f386 with identical code - the nine changed lines lie inside the three tests alone, of the module's 33 (ast over b448957b0's file, at this fill; release 4.5's focused re-review, R45-RR-2); no browser module ran at the revision's own tree
- CI_CITATION: read 2026-12-17T06:10:24Z by full SHA (24edd02775c02c43e18213b54cd3c2068e6f3718) and by branch main, both views the same three runs, each completed/success on that SHA - the lead's read (/home/claude/cpt-r45-20261216/lead/fill/reads/ci-citation-24edd027-20261217T061024Z.txt, sha256 73ea765943ab536d; D1020, DECISIONS.md line 26275; D1031, line 26330): CI (push) completed/success, run 49944211429 (2026-12-17T00:44:47Z to 01:07:20Z); secrets-scan (push) completed/success, run 49944211479 (00:44:47Z to 00:45:24Z); cpt-studio (push) completed/success, run 49944211233 (00:44:47Z to 02:08:08Z) - by branch, the newest runs on main, none after them at the read; the read records no attempt number (its first query asked a field this gh build lacks: 'Unknown JSON field: "attempt"'), and D1020 names no failed attempt of these three; failed attempts on the way, each named with its re-run: PR #1578's cpt-studio run 49836013284 failed once on the known second-factor race (attempt 1: Ran 5596 tests, failures=1, tests.test_second_factor 'AssertionError: 3 != 8', D911's flake - D1001, line 26180) and its failed job was re-run green (attempt 2: Ran 5596 OK, skipped=20; both views 3 of 3 success at 19:35Z: CI 49836013166, cpt-studio 49836013284, secrets-scan 49836013179 - D1002, line 26185), and main on its merge commit b6f4517ab3acfe1b992f9fd5e4b702382d425904 all success in both views (CI 49886393642, cpt-studio 49886393709, secrets-scan 49886393326 - D1006, line 26206; in the read's branch view too); PR #1579's cpt-studio run 49886735823 on 9d5e0f386 failed at the CI script's release-4 pin with every test passed (D1003, line 26191: fixed test-only as 3d874c800), its runs on 3d874c800 - CI 49903390251 and cpt-studio 49903390153 - failed in their first minute on a Docker Hub image pull (D1004, line 26196), were re-run twice (D1004; D1005, line 26199) and then succeeded, with secrets-scan 49903390171 (D1010, line 26223), and on the final head b448957b0 CI 49928911687, cpt-studio 49928911616 and secrets-scan 49928911778 each succeeded in both views (D1014, line 26245); merged by bash scripts/merge-pr.sh as 24edd027 at 00:44:43Z (D1014)
- REHEARSAL_RESULT: PASS - `rehearsal_r45.sh all` at the revision (R45_REV=24edd02775c02c43e18213b54cd3c2068e6f3718; r0 release 4.4's c17aba6df8f6, r1 24edd02775c0; REHEARSAL_DIR /home/claude/cpt-r45-20261216/rehearsal-1, a fresh folder; the lead's run, D1023 and D1024) after its selftest (03:05:29Z: dk self-test 32 of 32 refused, 2 rehearsal shapes accepted), 2026-12-17 03:05:29Z to 03:10:48Z, its verdict `REHEARSAL PASS: every GATE line of both logs a PASS - live0, forward, bulk, back and again each passed every gate it writes, no GATE FAIL line; the load lines m, s, b and f every sample 200 (RUNBOOK-r45.md item 3)` (03:10:48Z, the console's last line); its steps `live0: 13 gate(s) passed, 0 failed` (03:07:29Z), `forward: 17 gate(s) passed, 0 failed` (03:08:35Z), `bulk: 7 gate(s) passed, 0 failed` (03:08:58Z), `back: 12 gate(s) passed, 0 failed` (03:09:41Z) and `again: 11 gate(s) passed, 0 failed` (03:10:48Z) - 60 GATE PASS lines in harness/logs/rh.log and no GATE FAIL line (counted at this fill: 60 and 0); release 4.5's package review's R45-REV-2 steps ran: back's `GATE PASS document r44 under release 4.4: 1 1 round(s), every one page_facts NULL` (03:09:32Z) and again's `GATE PASS page check of document r44 as a (customer-2026-12-16): 200 document.page_check null` (03:10:48Z); the installer's own migration_safety on the revision's archive: 27 studio migrations and 7 of the other apps, all safe (logs/rehearsal.log line 7; r0's 26 and 7, line 4); the migrate applied exactly `Applying studio.0032_codinground_page_facts... OK` (harness/logs/rh.log line 104); the load lines each read once, every sample 200 (m 14, s 95, b 114, f 211); the image phase as measured: IMAGE_BUILD_TIME c17aba6df8f6 docker build 0.5 s (the whole build step 11.1 s), 24edd02775c0 docker build 4.1 s (12.6 s), PIP_LAYER_SECONDS 19 'cached' (r1's pip layer from an earlier build), and the rehearsal's own second build with the cache warm 0.4 s (never the act's expectation); the images built cpt-r45-test:c17aba6df8f6 sha256:77c00685a3ef6c503521093aa3c945ded1a2a9e4f98113715284e6badc74997a and cpt-r45-test:24edd02775c0 sha256:ae3d38edf0aa763fb15b3acab4b125d904ef23fad607b56786a9e2cf34cb11e8; MIGRATE_SECONDS 3.8 s; CODING_PAUSE_0 5.1 s; ACT_MINUTES 2 (image 4.1 s, PIP_LAYER_SECONDS 19 s added, converter 20.7 s, the pre-app reads 4.1 s, app 22.0 s, verify 0.5 s: 70 s on the test copy, rounded up); `all automated steps ran: nothing by hand` (03:10:48Z); the teardown at 03:11:37Z (its six containers and its network removed; the images kept, cpt-r45-test:24edd02775c0 item 8's DRY_IMAGE); /home/claude/cpt-r45-20261216/rehearsal-1/RESULT.md (sha256 d0fa6611435482f2, written by the lead from the two logs: D1031, line 26330), logs/rehearsal.log sha256 eabda8c0ac2b769f (71 lines) and harness/logs/rh.log sha256 45c750797fdd1cbf (327 lines), each equal to RESULT.md's at this fill; the consoles /home/claude/cpt-r45-20261216/lead/rehearsal-1-20261217T030529Z/selftest.txt (sha256 127e6bfdbd0406c9), all.txt (093fef82cff8ac11) and teardown.txt (fcb7ac1357e6b5eb); run with rehearsal_r45.sh 69b0e71f272bc593 (the package's at the batch of record, 01:37Z to 02:45Z, and at repair B's start, 04:34Z: scratch/repair45b-20261217T043441Z/package-before.sha256) and rehearsal_harness_r45.py 9c2976c38fc4c9fa (unchanged since 01:12Z, the package's now); rehearsal_r45.sh changed since by repair B in words alone - four comment blocks (its header, build_one's and pip_layer's: R45-RR-5; the warm rebuild's: R45-RR-6) and the warm-rebuild log line's text (R45-RR-6; PACKAGE-NOTES.md) - now 1c6ec3c68802fee9; D1024 (DECISIONS.md line 26293)
- PAID_CHECKS_RESULT: PASS at 24edd02775c02c43e18213b54cd3c2068e6f3718 - the release-candidate paid test (the plan's section 3; D1018, D1019, D1022), the released code paid, no carry by judgment. CPT, on the RC probe copy at the revision: the page warnings' probes in three pairs (P1 a and b, P2 i and t, P3 c), all 29 RC checks PASS - the coding as keyed (43249 x1 EXACT; c ASKED), the page key AS KEYED, the stored page check at cptstudio-page-check@3 with the sent PDF's sha256 and numbers and fixed words only, a's and b's draft PDF report, a's and b's reader input equal to round 1's: RC P1, RC P2 and RC P3 PASS; 20 real sends settled, $3.717672. Dictation, the N07 pair (the lab's RC45: n07-short, n02-realistic), its requests built by the revision's code and sent through release 4.4's image cpt-studio:c17aba6df8f6 (its send path the revision's, byte for byte): both PASS - every row written, no value on another row, bold only where the writer's mark equals the checker's run (4 of 6 and 10 of 16 value cells), no limiter outside the bold - and the print check ALL HELD (no trailing mark; the signed Word and PDF drawing the bold); 5 real sends settled, $0.881240. $4.598912 in all, on the main account (D971). Such a test cannot show: a real doctor's document or words (five made-up EGD PDFs, two made-up dictations); a rate (each document sent once: D989's 38 documents hold the rates); live (a test copy and the lab, never live's database, worker, files or a member's use - the page check's first live run is a member's); the page check's UNCOVERED limit (D995: a hidden text layer the hidden-text rule misses stays a known limit, never a probe); the lab image's own credential loader (credential-named, never hashed: the lab's known limit) or the PDF's heavier rule (a drawn line, not read); the switch-back (INSTALL-DELTA rows 21 and 22). - taken word for word from PAID-CHECKS.md's PAID_CHECKS_RESULT paragraph (lines 62 to 77; PAID-CHECKS.md sha256 91dfbb112a1d71f3, its sha256 list row; t_docs green on these inputs: tests/t_docs_r45.py 93 of 93 at 05:32:49Z (scratch/repair45b-20261217T043441Z/runs/final-docs.log), PAID-CHECKS.md and both ledgers unchanged since (their file times 04:56:34Z, 03:03:24Z and 01:55:36Z), t_docs not re-run by this fill), every figure in it read again at this fill by kind through its ledger's bound, figures only: the RC probe copy's ledger /home/claude/cpt-probes-rc45-20261217/ledger/LEDGER.jsonl (sha256 99149c5b014873f4, 19 rows, its last the copy's down at 2026-12-17T03:03:24Z, none after it) - 5 documents, each read 3 times with the same runs, 20 sends succeeded, 18 of the 19 rows naming release 24edd02775c02c43e18213b54cd3c2068e6f3718 and the down row none, all 19 pinned - specialty_text 5 $0.293840, specialty_pages 5 $0.178336, coding_reader 5 $1.262480, coding_checker 5 $1.983016: $3.717672, the pair rows' lane_c_usd P1 1.471944, P2 2.800128 and P3 3.717672, each completed under its $10 cap, and the RC checks a 7 of 7, b 7 of 7, i 5 of 5, t 5 of 5 and c 5 of 5 PASS (29; the runs' own RC lines /home/claude/cpt-r45-20261216/rc/chain-20261217T025124Z/pair-P1.txt to pair-P3.txt: RC P1, RC P2 and RC P3 PASS); the lab's ledger /home/claude/dictation-tables-auto-20261208/paid-lab-r45/LEDGER.jsonl (sha256 e421fa6df46e6e20, 353 rows), its run plab45-20261217T015219Z-7e0b9a alone (rows 342 to 353, the ledger's last, none after) - 5 reserves and 5 settles, dry false, each HTTP 200, the returned model claude-fable-5-2 - first 2 $0.492440, text 1 $0.245232, check 2 $0.143568: $0.881240, the run's summary spent_usd 0.881240 (runs/plab45-20261217T015219Z-7e0b9a/summary.json, sha256 92c99bf9b772b249: pair RC45, mode real, revision 24edd02775c02c43e18213b54cd3c2068e6f3718, image cpt-studio:c17aba6df8f6), its score rows n07-short PASS (rows 3 of 3, no value on another row, bold 4 of 6 value cells, equal 4, limiters 2 in and 0 out) and n02-realistic PASS (rows 8 of 8, no value on another row, bold 10 of 16, equal 10, limiters 8 in and 0 out); the print check /home/claude/cpt-r45-20261216/rc/chain-20261217T014958Z/print-check.txt (sha256 be4de046f9ecd839): "2 documents; ALL HELD"; the send-path guard /home/claude/cpt-r45-20261216/rc/dict/SEND-PATH-GUARD.json (sha256 d901e8265378d1fb): "SEND PATH UNCHANGED"; $3.717672 + $0.881240 = $4.598912 (the release-candidate paid test at the revision itself, run 2026-12-17 - the
  plan's section 3: the page warnings' probes a, b, i, t and c on a test copy re-pinned to the revision, in pairs P1 to P3,
  and Dictation's N07 pair - the lab's pair RC45, n07-short then n02-realistic - in the paid lab re-pinned to it - the
  released code, paid; no carry by judgment - unlike release 4.4's paid evidence, carried to its revision by the lead's
  judgment (D921, D925); PAID-CHECKS.md holds each claim to its ledger by kind)
- HELD_CHECK_RESULT: held_check_r45.sh c17aba6df8f6cb000905fe653a52712f26155627 24edd02775c02c43e18213b54cd3c2068e6f3718 at 2026-12-17T06:09:29Z, the lead's run (HELD_TREE /opt/meddoc-pro/.worktrees/r45-cpt-page-warn-20261216, detached at the revision; held_check_r45.sh c08515a68366ea32, its file unchanged since 2026-12-17T01:12:44Z and its sha256 list row; its output /home/claude/cpt-r45-20261216/lead/held-check-20261217T060929Z.txt, sha256 a722e981b5d3ab0d, 49 lines; D1030, DECISIONS.md line 26327), its last line `possibly held: 0`: first-parent merges #1579 #1578 #1577 #1576 #1575; 38 runtime files (38 under cpt-studio/); the positive control deploy-prod.sh named by 74 files; 44 declarations and reports naming a runtime file of the range - the 30 declarations each with every named revision an ancestor of the running revision (release 3's 43 of 43, release 4.4's own 7 of 7), so no READ IT and no POSSIBLY HELD line; the 14 reports evidence, which the script never counts as held: 13 with every named revision an ancestor, and docs/deploy-reports/20261215-cpt-studio-c17aba6d-release-4-4-install-and-live-check.md 1 of 2 - its other named revision, 01276f603f47389322a3a09c341ed4f882afead6, is #1575's merge commit (release 4.4's declaration landing, docs only), inside this range and an ancestor of the revision (git merge-base --is-ancestor, read at this fill) - JUDGED by the lead, D1030: "0 possibly held"; no READ IT or POSSIBLY HELD line to judge by name
- MAIN_DIFF (reading 1): main_diff_r45.sh /opt/meddoc-pro/.worktrees/r45-cpt-page-warn-20261216 24edd02775c02c43e18213b54cd3c2068e6f3718 origin/main --fetch at 2026-12-17T09:08:10Z (fetch rc 0; origin/main 24edd02775c02c43e18213b54cd3c2068e6f3718 - main is the revision itself), the line after `diff rc` 0 (EQUAL: no change under cpt-studio/, the door or the co-tenant check; console /home/claude/cpt-r45-20261216/release/act/main-diff-r45-20261217T090810Z.console, sha256 3a5f27f5a1f25d0f)
- OWNER_TOLD: 2026-12-17T05:37:46Z, 2026-12-17T07:14:36Z and 2026-12-17T09:01:53Z - three told messages, each one message and the last of its turn (its line's stop_reason end_turn, no assistant record after it before the next user record: read at this fill; RUNBOOK-r45.md item 5; D1028, DECISIONS.md line 26319; D1029, line 26324; D1034, line 26345; D1035, line 26351; D1037, line 26363; D1038, line 26371), the second correcting the first (its words: "Two corrections to my release 4.5 install notice. Nothing changes in the plan or the time, and you don't need to reply.") and the third moving the stay-off and the window and keeping the first two's other content (its words: "Everything else in my two earlier notices stays the same."), in session b2984a7a-23d8-4d4d-b0d7-db36c615c053's transcript, /home/claude/.claude/projects/-opt-meddoc-pro/b2984a7a-23d8-4d4d-b0d7-db36c615c053.jsonl: the first, line 167534, the assistant message uuid 0fc683a8-6960-4a54-8cd6-416993c5a488 at 2026-12-17T05:37:46.011Z, 3986 characters (3986 bytes as UTF-8), sha256 1e15be9ec8eae759b0800f6cff8b3f19678ac97c471edd00a87f1def4a6df412 (what installs - the scan warnings and their note on a code whose quotes the coding service did not locate, the one gap the warnings do not cover, told as "a small hidden text layer - under 50 characters, or fewer characters than the page shows outside its header and footer -" (R45-RR-1's threshold), coding unchanged but for a wait of up to about 3 minutes 15 seconds, the Dictation trim and bold, no switch -, the window and the stay-off, about 2 minutes with the site online, every open page reloading once (customer-2026-12-16), documents coded before the install, drafts in review (none holding a finished line check at the 05:35 UTC reading), the money with billing off (the page check free; "A table note costs about $0.10 more, and about a third take a minute longer, inside the $3-per-note Dictation ceiling"; the final paid test $4.60), synthetic-only unchanged, no live walk, the switch-back's limits, nothing needed from him); its text equal to /home/claude/cpt-r45-20261216/lead/TOLD-r45-1.md (sha256 b65c54bfc5f68ecf) but for that file's trailing newline (the next user record line 167539 at 2026-12-17T06:08:01.053Z, no assistant record between); the second, line 168327, the assistant message uuid 9b2e861e-e5bb-4513-a68e-651b07064bec at 2026-12-17T07:14:36.123Z, 1344 characters (1344 bytes as UTF-8), sha256 072347131be9f9cfcc1dccbe0584a5fce8068a8af9dde5fa5fcc277fe2e95ce1 (which codes get a scan note, told more exactly: a code or diagnosis gets one when its quotes could not be checked against the file - the coding service did not locate them in the file (the note naming the flagged page where it can), or it read them from hidden text behind a picture -, a quote it did check gets none, and a page listed only for being sideways or low-resolution never adds a note by itself; two switch-back limits the first had left out - a coding run left in an unknown state blocks the switch-back until his reconcile on admin.quillmd.com, a batch waiting for its date never, and a PDF report made under 4.5 served as stored with its 'Page checks' section while 4.4's print none -; and the remade-PDF sentence made exact: after reinstalling 4.5, a PDF report 4.4 made of a document 4.5 had checked is remade and counted once only if 4.5's check had something to print for it); its text equal to /home/claude/cpt-r45-20261216/lead/TOLD-r45-2.md (sha256 dca9d287b48c366a) but for that file's trailing newline (the next user record line 168404 at 2026-12-17T07:36:27.760Z, no assistant record between); the third, line 168786, the assistant message uuid ef245cb3-00fc-41c5-b729-663fc5090619 at 2026-12-17T09:01:53.242Z, 818 characters (818 bytes as UTF-8), sha256 7a6d2325bc2e131ca63f760f3aaceba33d4bf9be4bb19b6dc1ba3e6edb1bc7dd (the stay-off and the window moved earlier on the owner's offer (OWNER_REPLY): the stay-off from Thursday 17 December 09:15 UTC until he is told the install finished, the window Thursday 17 December 10:30-12:30 UTC - STAY_OFF_FROM and WINDOW are its words -, the record saved and its checks finished first, the switch about 2 minutes with the site online, the finish expected by about 12:00 UTC, and the fall-back to Saturday 19 December 02:00 UTC with nothing changed if the switch cannot start by 12:30 UTC); its text equal to /home/claude/cpt-r45-20261216/lead/TOLD-r45-3.md (sha256 26ebeac45cba2f54) but for that file's trailing newline (the next user record line 168791 at 2026-12-17T09:03:00.596Z, no assistant record between); each length and sha256 computed at this fill over the message's one text block, as release 4.4's declaration did (its four told lines recomputed first as the control - line 145483 2907 characters, 2915 bytes, sha256 480f3f5361da9ddd; 145600 1187, 1191, fac13328c3753202; 146217 726, 730, 6ae3328bc49ff359; 146280 886, 888, a34b12c68b5d1eab - and release 4.3's line 111984 2663, 2669, e47bc156ef320dc0, each its declaration's figures); the drafts number told is the before-told reading's r45_drafts_checked 0 (MAINTENANCE_TIMES) - item 8's one-line correction is named here if the Baseline's moves
- OWNER_REPLY: four messages from the owner since the first told message (line 167534, 2026-12-17T05:37:46Z), each the transcript's record of origin kind human, up to this fill's read (the transcript read through line 168969): 2026-12-17T07:02:54Z (line 168058, uuid 7517cdab-23ed-4184-974f-0af15ccac5e4, 07:02:54.352Z) his Fable chat's answer about the skip-the-questions work he had asked about, pasted whole - not about the install; the paste 31347 characters, sha256 8e3cf49b63142835 (D1032's figures), the whole message with its pasted_content tags and his words 31438 characters, sha256 792cbbb904524b23 - followed by his words "what did it tell is it usefull?" (answered in its turn, line 168143 at 2026-12-17T07:05:33Z, its turn's last message; D1032, DECISIONS.md line 26335, the lead's reading of the answer); 2026-12-17T07:07:28Z "i think we are good becuase most of the problem is on low quality or tsbled stuff which we covted in 4.7 if its true so ig ore it" (line 168175, uuid 7a289b87-4659-482a-9063-9785e5efdcc5, 07:07:28.492Z; that work parked on it, D1033, line 26341 - not about the install); 2026-12-17T08:54:36Z "what should i replied tell me the plan" (line 168539, uuid 61a40b84-72fd-4d00-b8c2-ac2222cdf666, 08:54:36.456Z; answered in its turn: no reply needed, his one task the stay-off, the plan in plain words - D1036, line 26357); and 2026-12-17T08:57:28Z "no one is wroking i got none if ku want u can run right now" (line 168645, uuid f6aad72e-45f5-43b5-bf5c-5a10246e9dbc, 08:57:28.222Z; the lead's reading, D1037, line 26363: an offer to install now - the stay-off and the window moved earlier on it and told in the third told message); none objects to a told item; the lead adds any later one, word for word with its time, before the commit

## Baseline (read-only, `2026-12-17T09:15:03Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r45.sh are binding)

baseline_r45.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r45.sh, baseline_diff_r45.sh and
post_check_r45.sh hold the declared baseline file to this block byte for byte):

    read_at 2026-12-17T09:15:03Z
    transaction_read_only on
    encounters 232
    revisions 233
    source_files 226
    contexts 106
    routing_runs 116
    provider_runs 621
    provider_runs_sent 585
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 2959
    reports 209
    jobs 817
    jobs_active 0
    users 17
    memberships 15
    workspaces 6
    login_attempts 238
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
    run_participant anthropic coding_checker succeeded 161
    run_participant anthropic coding_reader succeeded 161
    run_participant anthropic interpretation succeeded 3
    run_participant anthropic specialty_pages succeeded 5
    run_participant anthropic specialty_ref succeeded 2
    run_participant anthropic specialty_text succeeded 5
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
    encounter_state awaiting_answer 10
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 7
    encounter_state no_codes 4
    encounter_state other_specialty 1
    encounter_state ready 120
    encounter_state ready_for_review 8
    encounter_state reviewed 34
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 161
    run anthropic coding_reader succeeded t f 161
    run anthropic interpretation succeeded t f 3
    run anthropic specialty_pages succeeded t f 5
    run anthropic specialty_ref succeeded t f 2
    run anthropic specialty_text succeeded t f 5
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
    job code failed 3
    job code succeeded 161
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
    last_audit coding.round_done 2026-12-15T21:57:53Z 127030
    account amir human t owner t
    account ara human t reviewer t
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
    current_context_by_version none 144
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
    studio_codinground 164
    studio_codinganswer 21
    studio_codedecision 30
    studio_exportartifact 20
    jobs_code failed 3
    jobs_code succeeded 161
    runs_coding coding_checker succeeded 161
    runs_coding coding_reader succeeded 161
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
    workspace neurosurgery Neurosurgery present
    workspace orthopedic-surgery Orthopedic_Surgery present
    workspace vascular-surgery-vein Vascular_surgery_(vein) present
    member amir gastroenterology Gastroenterology owner t
    member ara bariatrics-weight-loss West_Medical reviewer t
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
    password_hashes_digest 4ed587c4571e8bac0576d858afeb18bdd3b4327928b857e2a362b99638e6fa0f
    operator_grant ops-agent ended
    operator_grant platform-operator standing
    audit_event account.provisioned 11
    audit_event answers.recorded 19
    audit_event assessment.created 186
    audit_event assessment.recompute_queued 12
    audit_event assessment.refreshed 20
    audit_event coding.round_done 161
    audit_event coding.round_failed 3
    audit_event coding.round_queued 164
    audit_event context.changed 17
    audit_event decision.recorded 93
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 232
    audit_event export.created 20
    audit_event export.reused 2
    audit_event member.password_changed 3
    audit_event operator.member_added 4
    audit_event operator.password_reset 2
    audit_event operator.specialty_added 1
    audit_event operator.viewed 134
    audit_event operator.workspace_created 1
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 310
    audit_event provider.finished 585
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 585
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    audit_event specialty.checked 5
    audit_event specialty.code_it 2
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 925
    r1_table studio_accessrecordrepeat 42
    r1_table studio_securityevent 27869
    r1_table studio_disposalevent 0
    r1_table studio_ratewindow 25
    r1_table studio_onetimetoken 4
    r1_table studio_secondfactorcredential 1
    r1_table studio_secondfactorrecoverycode 10
    r1_table studio_filekey 0
    r1_table studio_sessionaccountlink 0
    db_cgroup memory.max 536870912
    db_cgroup memory.swap.max 0
    db_hostconfig memory 536870912 memory_swap 536870912 shm 134217728
    encounters_coded 143
    encounters_round_state_outside_eight 1
    jobs_code_active 0
    table_rows studio_encounter 232
    table_rows studio_providerrun 621
    table_rows studio_codinground 164
    table_rows studio_accessrecord 925
    table_bytes studio_encounter 286720
    table_bytes studio_providerrun 16916480
    table_bytes studio_codinground 2187264
    table_bytes studio_accessrecord 1253376
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-16T19:14:08Z
    last_maintenance_weekly 2026-12-16T19:06:08Z
    web_db_connections 4
    web_db_connection_ages 2930,2808,1714,1410
    table_rows studio_codinganswer 21
    table_rows studio_user 17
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
    r41_column_set studio_workspace.added_specialties 1
    r41_column_set studio_codinground.specialty_check 7
    r41_password_others 2edae2a92565a3100990a88a9147229cdac09119c0be3c150cd578f5dd753d18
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
    r42_workspace_id gastroenterology ac7def49-7a0e-4db2-bf1b-8efe9fbfa0a8
    r42_workspace_id neurosurgery c19e918c-e640-4a8d-b11a-c27723bc861d
    r42_workspace_id orthopedic-surgery 49680997-2a2e-450b-8140-5109105f95bc
    r42_workspace_id vascular-surgery-vein a5aee3c0-9b01-4bd7-ab0e-0f6f80aaa17d
    r42_access bariatrics-weight-loss on
    r42_access bariatrics-weight-loss none
    r42_access gastroenterology on
    r42_access neurosurgery on
    r42_access orthopedic-surgery on
    r42_access vascular-surgery-vein on
    r42_security_events dictation.sweep 27804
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
    r45_column studio_codinground.page_facts absent
    r45_column_set studio_codinground.page_facts absent
    r45_drafts_checked 0
    --- co-tenants
    HOST                   EXPECTED  OBSERVED
      🟢 quillmd.com          200       200
      🟢 www.quillmd.com      200       200
      🟢 app.quillmd.com      302       302
      🟢 admin.quillmd.com    302>https://admin.quillmd.com/login/ 302 → https://admin.quillmd.com/login/
      🟢 pro.quillmd.com      410       410
    🟢 every judged co-tenant answers its expected status (4 distinct codes — the probe discriminates).

The database container:
`1c5498b3aacc1f5687e292fc4bc4c69553f2b601ceb43959e6e2ef2c2eb3f9cb sha256:1bea307dfb3ee30541a7acf7de14b58bcd6948da98e5d31a04c627c4d35ec64b 2026-11-26T06:48:03.550463829Z` (cpt-studio-db's id, image and start, read with the baseline; pre_app_r45.sh holds it before app
and post_check_r45.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:24edd02775c0; converter
  replaces release 4.4's converter with the revision's image.
- app: the migrate applies studio 0032_codinground_page_facts - the four rows below, and nothing else of the database
  moves (no table, content type, permission, index or beat row; every round's page_facts NULL; the stored states
  recomputed, none changed; no export made); the containers web and worker replaced 9150 -> 9151; quillmd-cpt's
  upstream to 9151 (STAGE_9151); release 4.4's image kept.
- verify: read-only.
- The live check, after the post-check: the GI agent's sign-in and sign-out rows and its reads - written after the
  post-check, so never in its comparison.

**Database deltas against the reading app ran on:**

Four rows, release 4.5's one migration (INSTALL-DELTA rows 1, 2 and 15), each as baseline_r45.sh prints it, its value
before app and after (RUNBOOK-r45.md item 10's awk reads exactly these four into EXPECTED):

    studio_migrations 31 32
    studio_migration_last 0031_codinground_specialty_check 0032_codinground_page_facts
    r45_column studio_codinground.page_facts absent jsonb/null/none
    r45_column_set studio_codinground.page_facts absent 0

The rows set aside - ordinary use's and the daily maintenance's, baseline_compare_r45.py's list, which pre_app_r45.sh,
baseline_diff_r45.sh and post_check_r45.sh all carry - are not compared by number; two more are post_check_r45.sh's
alone: r4_table studio_billingaccount (judged there: 0 with billing off) and dictation.sweep's count, which the worker's
dictation loop moves by one each 30 s tick, so before app baseline_compare_r45.py takes it as a count that may only grow
(a fall DIFFERS) and after app post_check_r45.sh judges every sweep since the Baseline reading by its content (its
standing counts one set throughout, every other count 0). Release 4.3's r43_bulk_rate - the bulk upload's rate windows -
falls with no member's use when the daily maintenance removes the windows older than a day, so baseline_compare_r45.py
before app and post_check_r45.sh after it take it as a count that may only fall (a rise DIFFERS). Every other row of the
reading is unchanged - release 4.2's dictation rows (content types 17, permissions 68, the indexes as read: no model or
index added), release 4.3's other five bulk rows, release 4.4's rows (its column as its app left it, its choose_mode
count and its 22 count rows) and release 4.5's r45_drafts_checked (each a count its use left, compared exactly) among
them - and the clinical counts - encounters, documents, rounds, runs, answers, decisions, exports, members, accounts,
dictations - identical: the column's definition `jsonb/null/none` was READ on a test database the revision's own
migrations built (tests/t_baseline_r45.py), never assumed.

## After the install: the live check (ordinary use, not a phase)

After post_check_r45.sh ends `post-check exit 0`: `live_check_r45.py --mode live` (GET, HEAD for the hashed static files,
the GI agent's own sign-in and sign-out): release 1 to 4.4's standing rows (both hosts' /health/ 200 with the revision's
digest, no release, no Server version, HSTS; /ops/ signed out 404; /login/, its cookies and the AMA line; /api/session's
keys, billing null; the console as the member 404; billing's 404s; the ended session replayed 401; the admin host's rows;
Dictation's routes as unknown to the agent and signed out, Permissions-Policy; the bulk upload's shell and /api/bulk) and
release 4.5's: /api/session with release 4.4's client header (customer-2026-12-09) 409 client_outdated and with the
revision's (customer-2026-12-16) 200; the shell naming the revision's hashed app.js and - new to the list - styles.css,
and the revision's hashed dictation.js and dictation.css read by their URLs - HEAD, signed out: no page the agent may
open names them (app.js b814309ebea6, styles.css f35d4c411dd3, dictation.js c89dd34a1e0a and dictation.css 44daf502d3e1 - /static/studio/app.b814309ebea6.js, /static/studio/styles.f35d4c411dd3.css, /static/dictation/dictation.c89dd34a1e0a.js and /static/dictation/dictation.44daf502d3e1.css: md5, first 12, of each file at the revision (git show, read at this fill; whitenoise's CompressedManifestStaticFilesStorage, cptstudio/settings.py line 145, STATIC_URL '/static/'; no url(), @import, import or source map in any of the four to rewrite, read at this fill), release_r45.json static_hashes' candidate values and DELTAS-r45.md's candidate block) - each 200 and immutable; and what every document coded before the install shows,
EXPECTED at install and read structurally: the shell carrying the review dialog's hidden page paragraph (id reviewPages)
and the served app.js carrying the words "coded before page checks" (its CODED_BEFORE, cut from the revision's own
app.js) - a round release 4.4 coded has page_check null and its uncited lines the uncited note (INSTALL-DELTA rows 7 and
15). The live check opens no document and sends nothing new: no route was added (row 6), and it sends no POST but the
agent's own sign-in and sign-out (release 4.3's design); the page check's first live run is a member's. No live walk is
planned: no account the lead can sign in with on live may dictate (release 4.4's act report; D689), so the paid run of
the released code is the release-candidate paid test (PAID_CHECKS_RESULT) - its CPT half end to end on a test copy of
the revision, its Dictation half in the paid lab: requests built by the revision's code and sent through release 4.4's
image cpt-studio:c17aba6df8f6, no speech engine, web or worker -, never a real doctor's visit (AGENTS.md: production
verification).

## The access log, the hour before against the hour after

access_report_r45.sh at S3 + 1 h: by route template, Dictation's and CPT Studio's templates as release 4.4 printed them
(no route added); any 5xx of the new web in its first hour but /health/ is STOP AND JUDGE.

## Must not change

The clinical counts; every row but the set-aside ones and the four declared; release 4.2's dictation tables, their rows
and the five practices' switches; release 4.3's bulk rows; release 4.4's rows; the stored reports (no export made, no
stored release 4.4 PDF made again: INSTALL-DELTA row 16); the speech key's copy and the coder's copy (unread, unrotated);
nginx's quillmd vhost and every co-tenant; the database container; release 4.4's image (kept: the switch-back's way back).

## Validation per phase

Each phase's receipt read before the next (receipt.py); BASELINE PASS before image; PRE-APP PASS before app (one migration
pending, release 4.4's pair on 9150, release 4.5's rows absent or a count); verify ok; post-check exit 0 (the four
declared rows moved exactly, every round's page_facts NULL, the drafts row as read before); live check exit 0; the access
report clean.

## Rollback per phase, and its limits

- Before app: nothing to undo (release 4.4's pair serves throughout; the new converter speaks the converter's protocol).
- From app on: `act_r45.sh switch-back` to release 4.4's pair (`--provider-mode disabled --coding-mode live
  --authorization-ref docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`), after switchback_read_r45.sh
  and a recorded decision; quillmd-cpt back to STAGE_9150. The migration is not undone: the column stays, and release
  4.4's own inserts leave it NULL (INSTALL-DELTA row 21 (a)). Its limits, told to the owner before the commit:
  1. release 4.4's pair restarted by the switch-back runs Dictation's sends DISABLED (the installer gives a switch-back's
     earlier pair neither Dictation mode: no speech engine, no note writer) - Dictation Studio shows, nothing is
     transcribed or written, until a forward install; Try again and Write it again fail unavailable with nothing sent
     (row 22 (g));
  2. an unknown coding run touched since app refuses it until the owner reconciles on admin.quillmd.com (release 4.2's
     limit, kept); release 4.4 runs the date stage, so a batch waiting for its date never refuses it;
  3. release 4.5's CPT data, which release 4.4 reads otherwise - no wrong code in any case - listed by
     switchback_read_r45.sh: the page warnings are gone while release 4.4 serves, the rounds release 4.5 checked keeping
     their page_facts unread (row 21 (a)); a release 4.5 page meets release 4.4's 409 and reloads into release 4.4's
     (row 21 (b)); a stored release 4.5 PDF is served as stored, its Page checks section kept, and the PDFs release 4.4
     makes print none (row 21 (c)); after a forward install again, the rounds release 4.4 coded read "coded before page
     checks", and a PDF release 4.4 made of a round release 4.5 checked is made again at its next request only when
     release 4.5's check of that round prints something - a check that did not run or did not read every page, or found
     something (customer.page_mark, pagecheck.prints; row 21 (c)) - counted once toward the member's and the practice's
     export limits, as any report made again is (exports.create calls the limit's charge before it makes one); otherwise
     it stays current and counts nothing (a copy still current never counts: DELTAS-r45.md section 9);
  4. release 4.5's Dictation data, which release 4.4 reads otherwise - no wrong note in any case - listed by
     switchback_read_r45.sh: a draft holding the writer's bold marks reads plain and its trailing marks come back
     (row 22 (a) and (b)); a cell the trim emptied and the doctor typed is replayed as his Edit (row 22 (c)); a draft in
     review whose line check finished under release 4.5 over trimmed words is refused at Sign ('check_lines') - its check
     needs the note writer, which the switch-back's pair has not, so it ends unavailable and each fixed line is kept by
     hand (row 22 (e), the plan's addendum: D995); a note signed under release 4.5 is served from its stored files, its
     bold kept (row 22 (f)); a release 4.5 Dictation page meets release 4.4's 409 (row 22 (h)).
- An app that did not end exit 0: rollback-app by hand through the door, the database judged row by row first.

## Known limits

- The page check and the trimmed and bold cells have no switch: every practice has them once release 4.5 serves.
- The page check's own limits are the rulings' (docs/foundation/rulings/2026-12-16-cpt-studio-release-4-5.md): a quote
  cited from a hidden text layer the hidden-text rule misses is an UNCOVERED known limit (D995, its threshold corrected
  by D1026-D1027: R45-RR-1).
- The switch-back's limits above (INSTALL-DELTA rows 21 and 22): row 22 (a) proved by release 4.4's own code reading a
  release 4.5 marked draft as the same draft unmarked (D981's replay); rows 21 (c) and 22 (e) read in release 4.4's code
  (its changed_since and its line context); never on the live host, and no release 4.5 data was switched back on the test
  copy: the rehearsal's back step reads release 4.4's pair with no Dictation mode and no note writer, and uploads a
  document through release 4.4's web with release 4.4's own client build - release 4.4's own code inserting its coding
  round while the column exists - whose page_facts NULL is read in the database, and after the second switch forward
  through release 4.5's API, document.page_check null (release 4.5's package review, R45-REV-2: INSTALL-DELTA row 21
  (a)).
- The paid figures are the labs' (made-up notes and made-up EGD pages); no real doctor's document or dictation was
  paid-checked.
- Release 4.4's own limits stand: its act report's sections "Known limits (from the declaration; unchanged)" and
  "Deviations and findings" (docs/deploy-reports/20261215-cpt-studio-c17aba6d-release-4-4-install-and-live-check.md).

## What is not claimed

- That the page check works on a real doctor's document, or the bold cells on a real doctor's words: the paid evidence
  is the labs' made-up documents; the page check's first live run is a member's.
- That the rehearsal at the revision passed until REHEARSAL_RESULT says so, or the release-candidate paid test until
  PAID_CHECKS_RESULT says so.

## Stop conditions

Release 4.4's, in release 4.5's phases: any PRE-APP STOP but a WAIT, a read that failed or a SWAP RESET ends the act
under this declaration (After a PRE-APP STOP); an UNEXPECTED line or any exit but 0 in the post-check or the live check
keeps the QUIET-HOLD and the stay-off until judged; a 5xx of the new web in its first hour but /health/ is STOP AND
JUDGE; an objection of the owner's to a told item stops the act before the next phase up to app (after app, the lead
decides the switch-back before the live check); MAIN_DIFF 1 stops before the commit or the merge.

## The window

STAY_OFF_FROM Thursday 2026-12-17 09:15Z (Thursday 17 December 01:15 Pacific, PST), until the owner is told the install finished - told in the third told message (line 168786) as "Please stay off CPT Studio, you and every member, from Thursday 17 December 09:15 UTC (Thursday 17 December 01:15 Pacific) until I tell you it's finished." (its bold marks aside); moved from the first told message's "from Friday 17:00 Pacific (Saturday 01:00 UTC)" (line 167534; its days Friday 18 December Pacific and Saturday 19 December UTC, D1028) by D1037, on the owner's offer (OWNER_REPLY); item 8's reading no sooner; WINDOW Thursday 2026-12-17 10:30Z to 12:30Z (Thursday 17 December 02:30 to 04:30 Pacific, PST) - told in the third told message (line 168786) as "Thursday 17 December, 10:30-12:30 UTC = Thursday 17 December, 02:30-04:30 Pacific." (its bold marks aside); moved from the first told message's "Saturday 19 December, 02:00-03:00 UTC = Friday 18 December, 18:00-19:00 Pacific." by D1037, that window the fall-back the third told message names ("If the switch can't start by 12:30 UTC, I stop safely with nothing changed, and we go back to Saturday 19 December 02:00 UTC (Friday 18 December 18:00 Pacific). I'll tell you if that happens.") - taken under a new version of this declaration, never this one, the owner told in one line (RUNBOOK-r45.md, After a PRE-APP STOP: "a new version (the reading again, the told line if the window moves)"; D1037, DECISIONS.md line 26368); this declaration's window, Thursday 2026-12-17 10:30Z to 12:30Z (about 2 minutes, the site kept online), placed away from
MAINTENANCE_TIMES last_maintenance_daily 2026-12-16T19:14:08Z and last_maintenance_weekly 2026-12-16T19:06:08Z (baseline_r45.sh's read-only reading before the first told message (line 167534), read_at 2026-12-17T05:35:49Z, 1 min 57 s before it: /home/claude/cpt-r45-20261216/lead/baseline-r45-before-told-20261217T053549Z.txt lines 299 and 300, sha256 f1d3493024dec03f, its stderr file empty; read again at item 8 (item 8's reading at 2026-12-17T09:15:03Z: last_maintenance_daily 2026-12-16T19:14:08Z and last_maintenance_weekly 2026-12-16T19:06:08Z, the same, and r45_drafts_checked 0, the same: /home/claude/cpt-r45-20261216/lead/fill/item8/baseline-r45-item8-20261217T091503Z.txt (sha256 2e80d4c7a3ffcb96)); D1028, DECISIONS.md line 26319), and its r45_drafts_checked 0 (line 418) - the drafts number the first told message told, which item 8 holds the Baseline's to; the daily runs about 19:14Z each day (D1028: "daily ~19:13Z"), so the stay-off begins about 14 h 1 min and the window about 15 h 16 min after the last daily (2026-12-16T19:14:08Z), and the window ends about 6 h 44 min before the next, about Thursday 2026-12-17T19:14Z; the next weekly about Wednesday 2026-12-23T19:06Z (D1028: "weekly next on the 23rd"), about 6 days 6 h 36 min after the window's end; the owner told at 2026-12-17T05:37:46Z, 2026-12-17T07:14:36Z and 2026-12-17T09:01:53Z - three told messages, each one message and the last of its turn, each named with its line, uuid, length and sha256 in OWNER_TOLD (read at this fill; RUNBOOK-r45.md item 5; D1028, D1029, D1035, D1037, D1038); the drafts number told is the before-told reading's r45_drafts_checked 0 (MAINTENANCE_TIMES) - item 8's one-line correction is named here if the Baseline's moves; no changing phase up to app starts after the
window's end.
