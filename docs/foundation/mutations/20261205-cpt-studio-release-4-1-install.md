# Prospective declaration: CPT Studio release 4.1 (10120c4399f6 to 340f7c4cadce), the vein and bariatrics practices, the Excel download, accuracy-41 and the specialty check, installed blue/green over release 4 with the site kept online: migrations 0030 and 0031 (one nullable column each), the CMS reference facts imported and switched on (checker), the specialty check on, billing off, two practices provisioned, the web switched from 9150 to 9151, nobody signed out

<!-- Drafted 2026-12-04 by release 4.1's package builder, filled by the lead and committed as docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md - the directory the
ruled-act gate reads (docs/deploy-reports/ is evidence only; docs/foundation/deploys/ is the deploy gate's, not this
act's). Every upper-case name in double braces is a placeholder (PLACEHOLDERS.md says who fills it and from what read);
act_r41.sh refuses the committed declaration while one is left. The binding lines below (Revision to install, the pair
this act replaces, the act checkout in parentheses, The package as run, Feature settings at install, Billing at install,
Payment mode at install, Billing settings at install - no Approved line: billing is off -, the stages, the Baseline
block, the database container's line below it and the two database deltas tables) are read by act_r41.sh,
pre_app_r41.sh, baseline_diff_r41.sh, post_check_r41.sh and walk_check_r41.sh in exactly these forms: tests/t_docs_r41.py
and tests/t_lists_r41.py hold the package's DECLARATION-draft.md (the draft this was filled from) to them and to release_r41.json; this filled text is held to them only by those scripts' own reads at the act. -->

Authority: the owner's D632 ("Run to release": the lead recorded it as covering the install) and the lead's D631 (release
4.1 = main at the revision, billing off), D558 and D571 (Vascular surgery (vein) and
Bariatrics (weight loss) as specialties, provisioned as Neurosurgery and Orthopedic Surgery were; D575's neutral file
names; D577), D572 (the specialty check, its ten told defaults: TOLD.md), D529 (the CMS reference facts switched on;
D-R41-5 at the revision), the lead's D569 (the ICD-10-CM Table-and-Index archives), D604 and D607 (accuracy-41), D602 and
D616 (the told defaults corrected at the merge), D581 (release 4.1 retires the pinned billing-on package), D543 (release 4
installed 2026-12-02: the running pair this act replaces) and D458 (no questions: decide, do, record).
Standing authority (AGENTS.md: build, prove, ship, record); the ruled act through the door, `scripts/run-ruled-mutation.sh`.

## Delta shipped (release 4's installed revision to the revision)

- The full diff `10120c4399f64029656106fc668859cb72cb3e20..340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6`: 140 files changed, 29471 insertions(+), 901 deletions(-) - its first-parent merges
  #1552 to #1558: #1552 (51a474fc4, docs/cpt-r32-closeout-20261202: release 3.2's install records and release 4's rulings, documents only), #1553 (ead47e5ff, docs/cpt-r4-declaration-20261202: release 4's install declaration), #1554 (3d74dea8d, docs/cpt-r4-act-report-20261203: release 4's install report, documents only), #1555 (9bb7aa36b, feat/cpt-vein-bariatrics-20261203: the two specialties), #1556 (fe1d33a38, feat/cpt-xlsx2-20261202: the Excel download), #1557 (fcfb2e197, feat/cpt-accuracy-41-20261203: accuracy-41) and #1558 (340f7c4ca, feat/cpt-specialty-check-20261203: the specialty check); under cpt-studio/ 128 files; deploy/ byte-identical (`git diff --quiet
  10120c4399f64029656106fc668859cb72cb3e20 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 -- cpt-studio/deploy` exits 0: expected 0).
- The coding path CHANGES (`git diff --quiet 10120c4399f64029656106fc668859cb72cb3e20 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 --
  cpt-studio/studio/jobs.py cpt-studio/studio/fable cpt-studio/studio/specialty.py cpt-studio/studio/reference` exits
  1: expected 1), so release 4's G3 (byte-identical coding path) does not hold and is replaced by:
  the changed files named (7, `git diff --name-status 10120c4399f6 340f7c4cadce` over the four paths: M cpt-studio/studio/fable/prompts.py (#1557, accuracy-41: D-R41-3's one sentence, _INTERPRETATION, in both DX texts - classes 1 and 2 reverted, D604), A cpt-studio/studio/fable/specialty.py (#1558: the specialty check's three Fable reads, two and a referee), M cpt-studio/studio/jobs.py (#1557 and #1558: the official ICD-10-CM text given to the checker of a round coded with ICD10=checker, and the specialty check's gate before the coder's first request), A cpt-studio/studio/reference/guidelines/icd10cm-guidelines-fy2026.json and A cpt-studio/studio/reference/guidelines/icd10cm-guidelines-fy2027.json (#1557: the Official Guidelines' sections given to the checker, word for word), A cpt-studio/studio/reference/icd10cm_official.py (#1557: the official text for the checker, the guidelines' sections and the Tabular List's notes on the proposed codes), A cpt-studio/studio/specialty.py (#1558: a practice's specialties and the specialty check's gate) - the seven expected and nothing else; each a change the rulings made (D604 and D607 for accuracy-41, D572 for the specialty check), held by the revision's suite (SUITE_RESULT): expected studio/jobs.py, studio/fable/prompts.py and the new
  studio/fable/specialty.py, studio/specialty.py (the specialty check's gate), studio/reference/icd10cm_official.py and
  its two guidelines files studio/reference/guidelines/icd10cm-guidelines-fy2026.json and -fy2027.json, with whatever
  else the diff names, each judged here by name) and the paid checks (PAID-CHECKS.md: the specialty check's three pairs
  of its DESIGN.md 9.5 among them - a neighbouring specialty, an injected sentence, two notes in one file and a scanned
  page), every pair of the order passed on a test copy of this revision, a failed pair replaced by a NEW pair only
  after a judgment naming the document or the paid check itself (the runner, the test copy or a pair's expectation;
  never the specialty check's own pass or stop: review round 5, PKG-r5-3-2) - never the class rule, which commits no
  declaration
  (PAID-CHECKS.md; review round 4, PKG-r4-3-1) - before this declaration is committed (every pair of the order passed at 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6, in three ledgers under /home/claude/cpt-r41-20261204/release/act/paid-r41/ - L1: vein PASS $1.4385 (vn-11 37765-RT x1 ready; vn-05 36478-LT x1 and 36479-LT x1 ready), bariatrics PASS $1.5697 (ba-07 43291 x1 ready, 43247 not_supported; ba-05 43889 x1 ready, 43235 and 43999 not_supported), specialty PASS $0.8710 (gi-05 passed the check and coded 99213 ready; or-03 in the GI practice stopped other_specialty, no coder run), specialty-2 PASS $0.2291 (vn-04 in the bariatrics practice and the injected knee note in the GI practice both stopped other_specialty, no coder run), specialty-3 PASS $1.0581 (the two notes in one file stopped other_specialty, no coder run; the scanned GI page passed and coded 45330 ready, 45378-53 not_supported), acc41-s-and-i FAIL $2.2462 (GI-227 passed: 74360-26 not ready; its control GI-208 failed on its expectation alone, every ready line as recorded) - L1/JUDGMENT.md kind: check, the paid check's expectation (D662), the NEW pair acc41-s-and-i-2 in its place; L2: acc41-s-and-i-2 PASS $1.9477 (GI-206 as recorded; GI-209 74330-26 needs_review, not ready - needs_answer in D525's recorded run, so not ready as recorded), acc41-controls-1 FAIL $0.3764 (GI-210, a surgical cholecystectomy, stopped by the specialty check in the GI practice - outcome unsure, three reads - and never coded; GI-218 not sent) - L2/JUDGMENT.md kind: document (D664), the NEW pair acc41-controls-1-2 in its place; L3: acc41-controls-1-2 PASS $0.8705 (GI-218 as recorded: 47000 and 76942-26 ready), acc41-controls-2 PASS $0.6902 (NEU-225: 62273 and 77003-26 ready as recorded, 72275 not_supported); two failures, neither the class rule's, no killed run, 0 runs of unknown cost; the programme $11.2976 known across every ledger (L3's last line's programme_known_usd 11.297576); class 3's evidence and its limits, as the package says them (paid_pairs_r41.json's whys; PAID-CHECKS.md, D662, D664): its must-change evidence is GI-227's passed entry in L1 alone (one document: 74360-26 ready in D525's recorded run, not ready here), in the pair that failed on its control's expectation and left the order; the NEW pair acc41-s-and-i-2 cannot show class 3 working (no unsent case like GI-227; both its documents' radiology lines were held in the recorded run) - it shows no radiology line made ready; its must-not-move evidence is GI-208's L1 lines as judged (74328-26 ready as recorded), GI-218 (76942-26) and NEU-225 (77003-26) ready as recorded, and GI-206 and GI-209 held as recorded; accuracy-41's named residual (an interpretation documented away from "interpreted by me", its BUILD.md residual 3, described on GI-208) was measured on GI-208 alone (L1: 74328-26 ready as recorded); its second named control, GI-210 (a documented interpretation), was never measured - nothing replaced it: acc41-controls-1-2 is GI-218 alone, that pair's own second control (the owner was told otherwise at 14:48:00Z and corrected at 17:44:19Z)) - the
  rehearsal's specialty step is not among them: its coder disabled, it writes its stops by hand with 4.1's own writers
  (no read, no gate decision).
- What it carries: the two specialties (PR #1555 (9bb7aa36b, feat/cpt-vein-bariatrics-20261203, "Add Vascular surgery (vein) and Bariatrics (weight loss) like the other specialties (D558)"): their categories - provision.py's SPECIALTIES,
  settings' SPECIALTY_SLUGS -, the installer's SPECIALTY_NAMES and their 25 synthetic verification documents; no
  prompt); the Excel download of an approved report (PR #1556 (fe1d33a38, feat/cpt-xlsx2-20261202, "Excel download of the approved coding report (D437), on release 4")); accuracy-41 (PR #1557: the radiological S&I
  paragraph, class 3, alone - classes 1 and 2 reverted at the revision, D604, D607 - and the ICD-10 official text block
  for the checker); the specialty check (D572: two Fable reads of every upload and, only when they do not settle it, a
  referee, a stop before coding when a document looks like another specialty or the reads cannot tell, the person's
  "Code it" or "Don't code it", a practice holding several specialties); the CMS reference facts' import and switch (the
  cms-facts phase, CMS_FACTS checker) and the ICD-10-CM Table-and-Index archives (the icd10cm-tables phase).
- Migrations 0030_workspace_added_specialties (studio_workspace.added_specialties, JSON, null) and
  0031_codinground_specialty_check (studio_codinground.specialty_check, JSON, null): one AddField each, no default, no
  index, no data step; the image phase's gate reads them safe (`migration_safety: 26 migrations, all safe`, the same line, one verdict for all 26, 0030 and 0031 among them (the rehearsal's build of 340f7c4cadce, 2026-12-05T08:22:17Z, rehearsal-2's logs/rehearsal.log; release 4's build read `migration_safety: 24 migrations, all safe`):
  the installer's own migration_verdict at the revision); each takes its table's ACCESS EXCLUSIVE lock for the catalogue
  change alone (studio_workspace, studio_codinground), measured on the rehearsal: 3.3 s for the
  whole migrate.

Revision to install: `340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6`, main at D631's revision. Release 4's installed revision, the pair this act
replaces: `10120c4399f64029656106fc668859cb72cb3e20` (installed 2026-12-02, D543: image cpt-studio:10120c4399f6 =
sha256:8a763b1870b827fbd877c7730ba2314582390dc542800b7a585b07288406eb41, its web switched 9151 to 9150; read before app
by pre_app_r41.sh: the running web's and worker's revision labels, the web on 127.0.0.1:9150; anything else a PRE-APP
STOP).

Run them from a clean, detached checkout of the merge commit that lands this declaration
(/opt/meddoc-pro/.worktrees/cpt-r41-act-20261205), every phase through /home/claude/cpt-r41-20261204/release/act_r41.sh,
which calls the ruled-act door, `bash scripts/run-ruled-mutation.sh --declaration
docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
<phase> --revision 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 --receipts /home/claude/cpt-studio-install-20261023 <the phase's fixed arguments>`, with
the door's ceiling RULED_ACT_MAX_SECS=9000, fixed in act_r41.sh, and no other RULED_ACT_* variable (-I: no folder of the
checkout on the installer's path, so no module beside it - one git ignores among them - is ever imported: review
round 2, PKG-r2-1-1).

The package as run (sha256, first 16; act_r41.sh compares the first eight at every phase - a difference refuses a
changing phase, and a read-only phase or switch-back writes it into its log as NOT-AS-DECLARED - and post_check_r41.sh
its own three, baseline_r41.sh, flat_credentials_r41.py and walk_paid_r41.py, a difference a bound stop): act_r41.sh
95d99b5b5998f6fb, pre_app_r41.sh 8d6157c8672b4910, post_check_r41.sh 33d333d5c8c75f33, baseline_r41.sh
65b3b8f257405edd, baseline_compare_r41.py 76218c8d28264ec5, baseline_diff_r41.sh 3eb06a5d59f42499,
live_check_r41.py 60e30ff3cd827842, access_report_r41.sh c956ee8617488db0, walk_check_r41.sh
ed729f228b3beb8c (its uploads mode after the post-check binds itself, live_check_r41.py, flat_credentials_r41.py
and walk_paid_r41.py to this paragraph), and the reads and helpers made around the act, held_check_r41.sh
6da55a777286872c (run before this declaration's commit: its digest names the version that ran),
flat_credentials_r41.py 0b9e85412e236a92 and walk_paid_r41.py 905f2456e5606c20 (the vein walk's paid gate, which
binds itself and live_check_r41.py to this paragraph as it runs, DECL_FILE naming this declaration: review round 4,
PKG-r4-3-2; review round 5, PKG-r5-0-0); release 4's baseline_r4.sh 0da400d53e908a1d, release 3.2's baseline_r32.sh
605403c8b1c255d2, release 3's baseline_r3.sh a95c983e48a9a210, release 2's baseline_r2.sh dcf5401032366595, release 1's
baseline_r1.sh d5b0f7a51d3a615a, release 2 of the admin move's baseline_i.sh fb6ae0e5f0d96fa5 and
install-judge/live_baseline_j.sh 791ef3b531021b6c, unchanged, each run by baseline_r41.sh only at its full sha256.

Only that paragraph binds the package: act_r41.sh and post_check_r41.sh read it from its first line to the blank line
after it, each script named there with one digest; a digest quoted anywhere else in this declaration binds nothing.

Feature settings at install: `CPT_STUDIO_ICD10=checker CPT_STUDIO_AUTO_ANSWER=off CPT_STUDIO_ANSWER_EFFORT=high CPT_STUDIO_FEATURE_SPECIALTIES=all CPT_STUDIO_CMS_FACTS=checker CPT_STUDIO_SPECIALTY_CHECK=on`.
D-F-45 confirmation: not needed: AUTO_ANSWER off, as release 4 installed it. The first four are release 4's, unchanged;
CMS_FACTS checker is the owner's D529 (the revision's installer constant, D-R41-5); SPECIALTY_CHECK on is the default item 5's
message tells the owner (RUNBOOK-r41.md; TOLD.md 10: "one setting can turn it off or make it watch without stopping"; ops/INSTALL.md). The
revision's installer names no CPT_STUDIO_SPECIALTY_CHECK_EFFORT: the check's reads run at the coder's effort (high).

Billing at install: `--billing off`.
Payment mode at install: `none`.
Billing settings at install: `CPT_STUDIO_BILLING=off CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`.

Billing stays off (D631): release 4.1 changes nothing of billing's state, writes no billing row, and act_r41.sh refuses
billing-grant and any `--billing` but off. The payment mode is `none` (D478): the revision's installer takes no payment
argument (act_r41.sh refuses one that names `--payment-mode`). This install RETIRES the billing-on package
(/home/claude/cpt-billing-on-20261203/release/, D581): it is pinned to release 4's revision (its RUNBOOK item 1,
act_bo.sh's pair check, walk_bo.sh's client) and refuses once release 4.1 serves; billing on later is a new package
derived for release 4.1 under its own declaration. The billing-on package's review findings this package carries are
named in BUILD.md (hashed_js, the untracked and hidden files and PYTHON* refusals, the receipts lock, the act lock, the
after-app phases under app's declaration, the environment never held in a variable).

The stages, the revision's HTTPS template rendered as install.render does it for each web port: STAGE_9150
`3532f50c8f7420c415962195be7635748d97d4b9c423df5d8190ba7fe12e578d` and STAGE_9151 `57e1bec0fd2260daf14230cb44d42fb5e35e58cad1fae141d842c5ff45ef0f19` (app's S3 writes STAGE_9151: release 4's web serves 9150, its own app
having switched 9151 to 9150; pre_app_r41.sh holds STAGE_9150 to quillmd-cpt before app, the stage live is served
through now, and both digests to the revision's HTTPS template rendered for each port by its installer's own render).

Held declarations (DEPLOYMENT_RUNBOOK 2.5): held_check_r41.sh on `10120c4399f64029656106fc668859cb72cb3e20..340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6`:
exit 0, run 2026-12-05T08:13:56Z with HELD_TREE=/opt/meddoc-pro/.worktrees/cpt-spec-20261203 (log /home/claude/cpt-r41-20261204/release/act/held-check-20261205T081356Z.log, sha256 8c0d4d6714c5877e0420ff82b8558df3decd715efa2e2a07a78686be1a24743c): first-parent merges #1552 to #1558, 73 runtime files (69 under cpt-studio/), its positive control 72, 45 declarations and reports naming a runtime file of the range, every named revision an ancestor of the running revision; 'possibly held: 3' - three READ IT lines, none POSSIBLY HELD, each judged here by name: docs/foundation/mutations/20261129-quillmd-front-page.md (QuillMD's front page on quillmd.com from a host nginx file of its own, quillfront, committed 16dfd6217 2026-11-29 and executed - its update-1 declaration's revisions are ancestors; it names cpt-studio/ops/install.py as material it read and holds no CPT Studio change: not held), docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md and docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md (the database container's swap limit restored in place - docker update, memory 512m and swap off - before releases 3 and 3.2, committed 3b4cfc721 and 61aa5a9fd and executed; no code: they name install.py's db_cgroup_problems as the check they satisfy; not held); and beside them docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md, which the held check did not read - it did not exist when the check ran on the revision's tree: the same restore before this declaration's baseline (D668), committed f4cb93e5 2026-12-05T16:31:28Z on docs/cpt-studio-db-swap-restore-20261205 and executed through the door 16:31:50Z to 16:31:57Z, exit 0 (swap.max 0, no restart); no code, it reaches main in this declaration's docs PR: not held (each POSSIBLY HELD or READ IT line judged here, by name; its last line's "possibly held" counts
the READ IT lines with them).

## What the owner and members see after the install

- Two new practices, Vascular surgery (vein) and Bariatrics (weight loss), each with an owner (who must choose a password
  at the first sign-in, within 72 hours of the provisioning phase: after that the written password is refused exactly
  like a wrong password, and an operator's reset of it on the console gives a new one and a new 72 hours - the
  revision's ops/INSTALL.md, STAFF_PASSWORD_UNUSED_SECONDS; review round 2, PKG-r2-3-2) and a review agent; their
  credentials written by the installer (the owners' to
  /etc/cpt-studio/initial-credentials-<specialty>.json, the agents' to ~/.cpt-studio/agent-credentials-<specialty>.json),
  never printed.
- An approved report downloads as Excel beside the PDF.
- The specialty check, ON, as RUNBOOK-r41.md item 5's message tells the owner (told in three messages, each the last of the lead's turn, their words kept byte for byte from the session transcript (b2984a7a): (1) 2026-12-05T14:48:00Z (D666; /home/claude/cpt-r41-20261204/decl/TOLD-as-sent-20261205T144800Z.md, 7937 bytes, sha256 ffa15a07b78e917669e5d95c9c805fb8aa562feebae49c8f471e1a2ba5411afa - the draft TOLD-sent-20261205.md was reworded before sending and is not the text): the ten defaults word for word with the corrections and limits of Dec 4 (D602, D616) and, under the same "(Dec 4)" heading in the message, review round 6's two of 2026-12-05 - TOLD 3's stop naming no specialty outside CPT Studio's five, and TOLD 10's "one setting" fixed in the release (watching or off a reviewed change and an install of its own; asked for before the install, an objection) -, TOLD 2's "a batch" and TOLD 8 not in this install, what the check measured beside TOLD 10, the paid checks' results ($11.30 in all; each pair's known cost told for the vein and bariatrics pairs alone, the specialty check's three pairs as one total and accuracy-41's as one, until message 3), the GI-surgery finding (told: his GI set's 40 documents include surgical notes; in a GI practice the check may not be sure such a note is GI's work and stops it for a person, as TOLD 4 says - one paid check, a cholecystectomy; an extra click, nothing coded wrongly or charged; proposed for 4.2: "Gastroenterology" naming the GI and gallbladder operations, or a General surgery specialty; wanted before 4.1, an objection; not told: that the check may instead read such a note as work not the practice's - the stop naming no specialty told only in general, beside TOLD 3 - nor D664's count), the window then 21:30Z to 01:00Z and the stay-off from 19:45Z (both superseded by messages 2 and 3), the new practices' sign-ins and their 72 hours, the live check's two documents and when "Live check document A" is answered, the Excel download, accuracy-41's cost (told as "about $0.08 more of Fable per checked document"; declared below as about $0.08 a checker request, every round coded with ICD10=checker - an answer or a Retry codes a new round -, so a document coded in several rounds costs it several times), the CMS facts' 2026 alone, billing off, the switch-back (told: documents the check stopped read as "failed" under release 4 until 4.1 is installed again; not told, among the limits Rollback per phase declares: that such a document shows "Could not finish" with Retry and a Retry under release 4 by an owner, a reviewer, the agent or an operator codes it unchecked (limit 2; the rehearsal saw release 4.1's backstop stop a queued one again on the switch forward, limit 5), nor that the Excel download, the specialty check and accuracy-41 are off until 4.1 serves again (limit 6) - item 12's told line carries limits 2 and 6 at a switch-back), the results told and not asked; (2) 2026-12-05T16:23:42Z (D667; /home/claude/cpt-r41-20261204/decl/WINDOW-MOVED-as-sent-20261205T162342Z.md, 826 bytes, sha256 9617c17a29d9ff31c668ef5607289f2ecf8d55c2fe80297c9f25c7b79eb0fe4e), at the owner's question of 16:21:51Z: stay off from 16:30 UTC (8:30 am Pacific), the install starting about 18:30 UTC (10:30 am Pacific), finished about 20:30 UTC (12:30 pm Pacific) - three times, no weekday, date or end of the window; (3) 2026-12-05T17:44:19Z (D669; /home/claude/cpt-r41-20261204/decl/CORRECTION-as-sent-20261205T174419Z.md, 2250 bytes, sha256 9495b5014062717d723bf65e8294fa9cf29753610ef1ae56df9f89246de53f8e): the window as declared below, in UTC and Pacific with its weekday and date, about 100 minutes, and what happens at its end (not started by 21:30Z: stopped and CPT Studio given back; started: finished whatever the hour, the owner off until told), the switch a little after 19:00 UTC, finished about 20:30 to 21:00 UTC; the correction that nothing replaced GI-210 and what class 3 was shown to do - its sentences calling GI-210 "the case the accuracy work was most unsure about" and GI-208 "a similar case" reversed the package's whys (the residual is described on GI-208, which was measured and held), corrected by message (4); every pair's verdict and known cost; the database's swap setting restored before the install (D668); (4) 2026-12-05T18:14:32Z (D670; /home/claude/cpt-r41-20261204/decl/RESIDUAL-CORRECTION-as-sent-20261205T181432Z.md, 707 bytes, sha256 aadc90ea69241b835aa847dd69a986fd9924b380e18870331e14dc96899aaf04): the correct reading - the case the accuracy work was most unsure about is GI-208, tested and keeping its billable radiology line, and only its second example GI-210 unmeasured, so the radiology evidence is stronger than message (3) said -, and the timing: the switch around 19:30 UTC (11:30 am Pacific), finished by about 21:00 UTC (1:00 pm Pacific), inside the window; no reply from the owner after 16:21:51Z before this commit): TOLD.md's ten defaults,
  word for word, with the correction of 2026-12-04 (D602, D616): TOLD 9 corrected - "Documents already coded are never checked again; a document an earlier
  version reviewed is checked when someone presses Review again."; TOLD 5 - "charged once" is for Code it, and Review
  again of an earlier review is never charged; and the two limits told with them - TOLD 3's (a vendor-like word inside
  the quote reads "the system" on the page; the console's content view shows the exact words) and TOLD 10's (going from
  watching back to stopping stops the documents the watch found in another specialty that were not yet coded, from the
  reads already paid for); and TOLD 10's "one setting" is the revision's installer constant (ops/install.py's
  SPECIALTY_CHECK; no file on the host and no console control holds it: ops/INSTALL.md), so watching or off is a
  reviewed change of it and an app phase under a declaration of its own, never this act (review round 6, PKG-r6-3-2).
  With billing off nothing is charged either way. Beside TOLD 3: a document of a specialty outside CPT Studio's five (a
  cardiology report, say) stops naming no specialty - "Stopped before coding: this does not look like <the practice's
  specialties>, which your practice codes." ("part of this document does not look like" for two notes) - with the
  document's own words (the revision's studio/specialty.py STOP_OTHER_UNNAMED, STOP_MIXED_UNNAMED; review round 6,
  PKG-r6-3-1). Not in this install, though the told words name them: TOLD 2's "a batch" (bulk upload, release 4.2: D631)
  and TOLD 8's dictated notes (no Dictation in the revision: the check's hand-off, specialty.from_template, has no
  caller; review round 2, PKG-r2-3-3).
- The CMS reference facts (the practitioner MUE tables of 2026 and the HCPCS Level II modifiers of 2026) used by the
  coder's checker for dates of service in 2026 alone: from 2027-01-01 a round is sent none, with no warning, until a
  later release pins CMS's 2027 files (Known limits); the ICD-10-CM Table-and-Index archives in the files volume for the
  ICD10 checker.
- Radiology (accuracy-41's class 3, D-R41-3; told to the owner, D604): the coder and its checker are told "Bill a
  radiological supervision and interpretation apart from the procedure only when the document states what the images
  showed.", so an S&I line whose document states no finding is meant to be left out or held, not billed ready.
- Nobody signed out; a customer page open on release 4's build (its client customer-2026-11-30) is answered 409 on its
  next request and asks to reload - it shows "CPT Studio was updated — reload the page to continue." and a Reload
  button, and waits for the click (it never reloads itself); the reload opens release 4.1's page (review round 4,
  PKG-r4-3-5).
- In the Vascular surgery (vein) practice, the install's own two synthetic documents, uploaded by its review agent at the
  live check (RUNBOOK 11.8), no member's: "Live check document A" (the GI walk note the specialty check stopped; the
  owner's Overview reads "One document may belong to another specialty. It was not coded or charged. Open it to choose
  Code it or Don't code it.") and the vein walk's document under its neutral name (coded; the walk's approval undone, so
  it waits in his queue; the answer for it is to leave it as it is - an answer to a question on it would start a new
  coding round at our provider cost: review round 4, PKG-r4-3-3). The answer for the first is "Don't code it" (final,
  never charged) while it reads "Other specialty?", and only after WALK
  UPLOADS OK (walk_check_r41.sh reads it stopped), which the lead's one-line message tells him (RUNBOOK-r41.md 11.8):
  either choice before that message makes the live check and walk_check_r41.sh read it not stopped - a false stop,
  judged by hand (review round 2, PKG-r2-3-1); "Code it" would code a GI note in the vein practice at our provider
  cost. Only a person at the practice can choose: the agent is refused and the console offers no choice.

## Cost and time

The window: Saturday 2026-12-05 18:30Z to 21:30Z (Saturday 5 December 10:30 to 13:30 Pacific, PST) (UTC and Pacific, each with its weekday and date, told to the owner: RUNBOOK-r41.md item 5),
about 100 minutes from image to the access report (the rehearsal's forward measured
about 2 minutes (117 s: release 4.1's IMAGE_BUILD_TIME whole build step 9.0 s, cache warm - uncached not measured -, plus logs/forward-start.txt's 08:22:47Z to the provision gates line 08:24:35Z, 108 s)), placed away from the maintenance due times (last_maintenance_daily 2026-12-04T19:07:48Z and last_maintenance_weekly 2026-12-02T19:04:38Z: the next weekly about 2026-12-09T19:04Z, away from the window; the next daily about 2026-12-05T19:08Z, INSIDE it - not placed away, a deviation recorded (D667): the act's comparisons set aside the rows the daily maintenance moves, the post-check takes the scheduled maintenance's own security events, and the daily maintenance is no job (studio/maintenance.py run_daily, run by the worker's main thread under its advisory lock): it writes no job, no provider run and no audit event, so it can make no BASELINE WAIT, every row of the reading it moves is a set-aside one, and the files it removes are orphans in the practice folders under originals/ and stale conversion folders in the worker's temporary folder, never reference/ (D669 corrects D667's clause)); WINDOW's end is the one
RUNBOOK-r41.md item 13's stop reads, never the minutes. The provider: the live check's two uploads alone - the vein walk's
coding of one short document and the stop document's two check reads (and the referee's, only when the two do not settle
it) - about 0.76 (0.6309, vn-11's own entry in L1's vein pair, passed - the walk keeps vn-11 -, plus 0.1320, or-03's two check reads in L1's specialty pair: 0.7630 - the ledgers' exact 0.630944 + 0.132048 = 0.762992) USD, from the paid checks' own records (the walk's document's own entry - vn-11's, or
the NEW vein pair's short document's when RUNBOOK-r41.md item 4 re-derived the walk - and the specialty pair's stop).
The specialty check, as the paid checks measured it at the coder's effort, costs us $0.0652 to $0.3764 and 5.5 s to 54.3 s of reads (the 17 documents of L1 to L3 at 340f7c4cadce, effort high every time: the lowest gi-05's, the highest GI-210's three reads, the referee's among them; the quickest vn-11's) a document
from then on, never the practice; TOLD 10 said about 20 to 75 cents and a minute or two: within TOLD 10 (no line of L1, L2 or L3 names a document in told10_above; the runner's TOLD 10 line reads within TOLD 10 for each of the 17).
Accuracy-41's official ICD-10-CM text (the guidelines' sections, with the Tabular notes on the proposed codes) goes into
the checker request of every round coded with ICD10=checker - every practice's, from app on - and costs us about $0.08
more a checker request, never the practice (the accuracy-41 build's estimate from characters, no provider count: median
~$0.083, max ~$0.096 at the coder's $8.00 a million input tokens; /home/claude/cpt-acc41-20261203/BUILD.md; review round
2, PKG-r2-0-6).

## Measured before this declaration

The rehearsal (rehearsal_r41.sh, r0 = release 4's revision, r1 = 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6): PASS - `rehearsal_r41.sh all` on 340f7c4cadce (r0 release 4's 10120c4399f6), 2026-12-05 08:21:58Z-08:26:03Z, exit 0, its last line `REHEARSAL PASS: every GATE line of both logs a PASS - files, forward, provision, specialty, back and again each passed every gate it writes, no GATE FAIL line; the load lines m, s, b and f every sample 200 (RUNBOOK-r41.md item 3)`; files 1, forward 4, provision 3, specialty 7, back 6 (X4's PASS among them) and again 4 gate(s) passed, 0 failed - 26 GATE PASS lines across both logs (25 in rehearsal-2's harness/logs/rh.log: the 25 step gates, X4's at 08:25:04Z among back's 6; and X4's verdict line in rehearsal-2's logs/rehearsal.log, 08:25:05Z), no GATE FAIL line; the load lines each read once, every sample 200 (m 12, s 89, b 105, f 128); every automated step exit 0; torn down (no cpt-r41-rh-* left, its network removed). RESULT.md in /home/claude/cpt-r41-20261204/rehearsal-2, sha256 85445738ec52ad99bcbcc01c3c7d238ef2b6798b0b72a3096a79ae04d289f575, written from logs/rehearsal.log and harness/logs/rh.log; run with rehearsal_r41.sh dcf3c98f83e072f9 and rehearsal_harness_r41.py b0d24133652d1f3e (after D658 and D660); its declared deviations: the again step's worker replays from an empty folder (D658), and wait_web and recompute copy the installer's S1 wait and S6 recompute (D660). The first run (rehearsal/, 08:11:47Z-08:15:33Z) ended REHEARSAL STOP, both causes the rehearsal's shape (D660): no value here is taken from it; its switch-back
to release 4 with the 0030 and 0031 columns present: `back: 6 gate(s) passed, 0 failed` (08:25:27Z) with `GATE PASS X4` (08:25:05Z; rehearsal-2's logs/rehearsal.log). The paid checks: every pair of the order passed at 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6, in three ledgers under /home/claude/cpt-r41-20261204/release/act/paid-r41/ - L1: vein PASS $1.4385 (vn-11 37765-RT x1 ready; vn-05 36478-LT x1 and 36479-LT x1 ready), bariatrics PASS $1.5697 (ba-07 43291 x1 ready, 43247 not_supported; ba-05 43889 x1 ready, 43235 and 43999 not_supported), specialty PASS $0.8710 (gi-05 passed the check and coded 99213 ready; or-03 in the GI practice stopped other_specialty, no coder run), specialty-2 PASS $0.2291 (vn-04 in the bariatrics practice and the injected knee note in the GI practice both stopped other_specialty, no coder run), specialty-3 PASS $1.0581 (the two notes in one file stopped other_specialty, no coder run; the scanned GI page passed and coded 45330 ready, 45378-53 not_supported), acc41-s-and-i FAIL $2.2462 (GI-227 passed: 74360-26 not ready; its control GI-208 failed on its expectation alone, every ready line as recorded) - L1/JUDGMENT.md kind: check, the paid check's expectation (D662), the NEW pair acc41-s-and-i-2 in its place; L2: acc41-s-and-i-2 PASS $1.9477 (GI-206 as recorded; GI-209 74330-26 needs_review, not ready - needs_answer in D525's recorded run, so not ready as recorded), acc41-controls-1 FAIL $0.3764 (GI-210, a surgical cholecystectomy, stopped by the specialty check in the GI practice - outcome unsure, three reads - and never coded; GI-218 not sent) - L2/JUDGMENT.md kind: document (D664), the NEW pair acc41-controls-1-2 in its place; L3: acc41-controls-1-2 PASS $0.8705 (GI-218 as recorded: 47000 and 76942-26 ready), acc41-controls-2 PASS $0.6902 (NEU-225: 62273 and 77003-26 ready as recorded, 72275 not_supported); two failures, neither the class rule's, no killed run, 0 runs of unknown cost; the programme $11.2976 known across every ledger (L3's last line's programme_known_usd 11.297576); class 3's evidence and its limits, as the package says them (paid_pairs_r41.json's whys; PAID-CHECKS.md, D662, D664): its must-change evidence is GI-227's passed entry in L1 alone (one document: 74360-26 ready in D525's recorded run, not ready here), in the pair that failed on its control's expectation and left the order; the NEW pair acc41-s-and-i-2 cannot show class 3 working (no unsent case like GI-227; both its documents' radiology lines were held in the recorded run) - it shows no radiology line made ready; its must-not-move evidence is GI-208's L1 lines as judged (74328-26 ready as recorded), GI-218 (76942-26) and NEU-225 (77003-26) ready as recorded, and GI-206 and GI-209 held as recorded; accuracy-41's named residual (an interpretation documented away from "interpreted by me", its BUILD.md residual 3, described on GI-208) was measured on GI-208 alone (L1: 74328-26 ready as recorded); its second named control, GI-210 (a documented interpretation), was never measured - nothing replaced it: acc41-controls-1-2 is GI-218 alone, that pair's own second control (the owner was told otherwise at 14:48:00Z and corrected at 17:44:19Z).
The package's tests: `tests: 16 of 16 exited 0; checks: 1230 of 1230 passed; summary sha256 e43174a9e402abbf` (the lead's D664 run, 2026-12-05T13:41:19Z to 13:43:12Z, the revision compared 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 in /opt/meddoc-pro/.worktrees/cpt-spec-20261203; summary /home/claude/cpt-r41-20261204/release/scratch/test-work-20261205T134119Z/summary.txt; TESTS.md; the package unchanged since: every file's sha256 PACKAGE-NOTES.md's; the package review: six rounds, ended at D657 (round 6 repaired and re-checked, no behavioural HIGH or MEDIUM left); changed after it, each recorded in PACKAGE-NOTES.md and judged by the lead, none of the twelve window scripts of "The package as run" among them: D658 (rehearsal_r41.sh, tests/t_rehearsal_r41.py: the again step's worker replays from an empty folder), D660 (rehearsal_harness_r41.py, rehearsal_r41.sh: wait_web and recompute, the installer's S1 wait and S6 recompute), D661 (paid_pairs_r41.json: the five controls' lines filled from D525's recorded run), D662 (paid_checks_r41.py, paid_pairs_r41.json, tests/t_paid_checks_r41.py: the controls held to class 3's measure, after three independent reviews; the NEW pair acc41-s-and-i-2), D664 (paid_pairs_r41.json, paid_checks_r41.py, tests/t_paid_checks_r41.py, tests/t_docs_r41.py: the NEW pair acc41-controls-1-2, the runner's shape check of recorded lines, the LINES count by D661's five)) (tests/run_tests.sh 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6). The gates on the revision (release 4's,
kept; RUNBOOK-r41.md item 2): the final full suite on the revision's tree (one run, D618's, whole: 2026-12-04T05:15:30Z to 05:53:07Z on 7625cbfd07e3e45d81898b3e1a23d956fd5b011e (worktree changes 0 at its start and end; summary /home/claude/cpt-spec-20261203/merge-main/suite/logs/suite.summary, sha256 d36fe18f233b1ea50267fbaeafa35187c39b722d6fedaa4a32cad585f416dcea; m_suite exit 0), standing for the revision: `git diff --quiet 7625cbfd07e3e45d81898b3e1a23d956fd5b011e 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6` exits 0, both trees 83d1086ce46aa9b152bee87d6679e2bce2fb06c9; Django 3,253 tests (1 skipped), the browser modules 64+5, web 30, ops 1,380 (2 skipped), verification 49 - 4,781 tests summed from the 133 module logs, every log OK, 3 skipped; node app.test.cjs 299 of 299, billing.test.cjs 105 of 105; test_walk.cjs as CI runs it 134 tests, 120 pass, 14 skipped, 0 failed; the CI script's own checks 20 PASS, 0 FAIL (manage.py check 0, makemigrations --check 0, release3 400 OK, release4 40 OK, identity 28 OK, pip_audit exit 0 "No known vulnerabilities found")); the walk's browser tests among
it (`ops/test_walk.cjs` with Playwright: `# pass` equal to `# tests` and at least the revision's CI browser floor, 0
failed, skipped, todo or cancelled - CI's runners skip every browser test: the same run's `test_walk.cjs (Playwright) exit 0: # tests 176 # pass 176 # fail 0 # cancelled 0 # skipped 0 # todo 0` (ops/test_walk.cjs, 2026-12-04T05:48:26Z): # pass equal to # tests, 176 at least the revision's CI browser floor 171 (scripts/ci/verify-cpt-studio.sh at the revision), 0 failed, skipped, todo and cancelled - PASS); the revision's runs - CI,
cpt-studio (scripts/ci/verify-cpt-studio.sh, with pip-audit) and secrets-scan - by full SHA and by branch
(read 2026-12-05T08:04:31Z by full SHA (`gh run list --commit 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6`) and by branch main filtered to that SHA, both views identical: CI (push) completed/success, run 47282549228 (2026-12-04T06:35:46Z to 07:04:43Z); cpt-studio (push) completed/success, run 47282548997 (06:35:46Z to 07:19:24Z; its job "CPT Studio checks and tests", step "Checks, migrations, tests and dependency audit" - scripts/ci/verify-cpt-studio.sh, pip-audit inside it - success); secrets-scan (push) completed/success, run 47282549117 (06:35:46Z to 06:36:24Z) - three of three, one per workflow of .github/workflows at the revision (test.yml CI, cpt-studio.yml, secrets-scan.yml); not part of the citation: three Dependabot Updates runs (event dynamic) on the same SHA at 11:32Z, two success and one failure (47326127421, a dependency-update job, not a gate on the revision's code); main's head at the reading 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 (D639's hold kept)). Anything else: this declaration is not committed.

## Baseline (read-only, `2026-12-05T17:48:23Z`; re-read immediately before the commit that lands this declaration; this act's preflight receipt and pre_app_r41.sh are binding)

baseline_r41.sh's reading, pasted whole between `read_at` and the co-tenants line (pre_app_r41.sh, baseline_diff_r41.sh and
post_check_r41.sh hold the declared baseline file to this block byte for byte):

    read_at 2026-12-05T17:48:23Z
    transaction_read_only on
    encounters 227
    revisions 228
    source_files 221
    contexts 106
    routing_runs 116
    provider_runs 601
    provider_runs_sent 565
    assessments 186
    proposals 2549
    clarifications 348
    decisions 63
    decision_invalidations 2
    audit_events 2855
    reports 209
    jobs 810
    jobs_active 0
    users 12
    memberships 10
    workspaces 3
    login_attempts 213
    reference_sources 2
    reference_facts 34665
    studio_migrations 29
    studio_migration_last 0029_r4_billing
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
    run_participant anthropic coding_checker succeeded 157
    run_participant anthropic coding_reader succeeded 157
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
    encounter_state awaiting_answer 8
    encounter_state extraction_failed 1
    encounter_state needs_clarification 47
    encounter_state needs_review 7
    encounter_state no_codes 4
    encounter_state ready 118
    encounter_state ready_for_review 8
    encounter_state reviewed 34
    run anthropic appraisal succeeded t f 4
    run anthropic coding_checker succeeded t f 157
    run anthropic coding_reader succeeded t f 157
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
    job code succeeded 157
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
    last_audit export.created 2026-12-03T16:40:33Z 176871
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
    current_context_by_version none 139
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
    studio_codinground 157
    studio_codinganswer 21
    studio_codedecision 26
    studio_exportartifact 16
    jobs_code succeeded 157
    runs_coding coding_checker succeeded 157
    runs_coding coding_reader succeeded 157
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
    audit_event coding.round_done 157
    audit_event coding.round_queued 157
    audit_event context.changed 17
    audit_event decision.recorded 89
    audit_event detail.answered 32
    audit_event detail.revoked 6
    audit_event encounter.created 227
    audit_event export.created 16
    audit_event member.password_changed 2
    audit_event operator.member_added 3
    audit_event operator.password_reset 2
    audit_event operator.viewed 134
    audit_event pipeline.resumed 8
    audit_event pipeline.stopped 8
    audit_event provider.counting 290
    audit_event provider.finished 565
    audit_event provider.reused 31
    audit_event provider.second_review_requested 2
    audit_event provider.sending 565
    audit_event report.generated 209
    audit_event revision.addendum 1
    audit_event revision.extracted 90
    sessions 0
    setting log_error_verbosity terse
    setting log_min_error_statement panic
    r1_table studio_accessrecord 724
    r1_table studio_accessrecordrepeat 23
    r1_table studio_securityevent 33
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
    encounters_coded 138
    encounters_round_state_outside_eight 0
    jobs_code_active 0
    table_rows studio_encounter 227
    table_rows studio_providerrun 601
    table_rows studio_codinground 157
    table_rows studio_accessrecord 724
    table_bytes studio_encounter 286720
    table_bytes studio_providerrun 16703488
    table_bytes studio_codinground 2113536
    table_bytes studio_accessrecord 1015808
    index studio_enc_ws_queue valid:studio_encounter
    index studio_enc_ws_time valid:studio_encounter
    index studio_round_open valid:studio_codinground
    index studio_run_in_flight valid:studio_providerrun
    index studio_run_round valid:studio_providerrun
    last_maintenance_daily 2026-12-04T19:07:48Z
    last_maintenance_weekly 2026-12-02T19:04:38Z
    web_db_connections 4
    web_db_connection_ages 3186,3155,2456,692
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
    r41_column studio_workspace.added_specialties absent
    r41_column studio_codinground.specialty_check absent
    r41_password_others 34c90021ddc343e041aef92c87869258eed215fefdf467b064a552783c6fd1f5
    r41_password_set owner-vein absent
    r41_password_set review-agent-vein absent
    r41_password_set owner-bariatrics absent
    r41_password_set review-agent-bariatrics absent
    r41_password_change owner-vein absent
    r41_password_change review-agent-vein absent
    r41_password_change owner-bariatrics absent
    r41_password_change review-agent-bariatrics absent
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
'{{.Id}} {{.Image}} {{.State.StartedAt}}'`, read with the baseline; pre_app_r41.sh holds it before app and
post_check_r41.sh after the act - no restart, recreation or re-imaging).

## Expected changes, per phase

- preflight, image, converter, preflight again: no row of the database; image builds cpt-studio:340f7c4cadce; converter
  replaces release 4's converter with the revision's image (or keeps one already running it), as release 4's act did.
- icd10cm-tables: no row of the database: the three pinned Table-and-Index archives copied into the files volume as
  reference/<sha256>.zip (a copy already there left as it is), its receipt naming each.
- cms-facts: the eight pinned files read, each copied into the files volume as reference/<sha256>.zip before its import
  (a copy already there left as it is - the 2026-Q4 MUE table's, from the reference phase - so seven new files, about
  11 MB), its receipt naming each (volume_path, copied); the 2026-Q4 MUE table is already loaded from this file (the
  importer says so and changes nothing), the seven others imported - in the database the rows in the first table
  below, nothing else (the importer writes no audit or security event; review round 6, PKG-r6-0-2: the copies were
  undeclared, a file no gate reads).
- baseline_diff_r41.sh runs before cms-facts only (it compares exactly, with no deltas, and reads the database
  container's line against this declaration's: a restart since it - a host reset - is a BASELINE STOP before image,
  review round 5, PKG-r5-0-2), and act_r41.sh refuses image - so every phase before app - unless its newest kept
  reading says BASELINE PASS under this declaration (review round 1, PKG-r1-1-3), made at most 900 s before image, and
  refuses cms-facts - the phase that writes live rows - unless such a PASS was made at most 900 s before it, its second
  run excepted only after a failure that may have moved a row, its receipt naming a file imported before the stop or a
  stop at an import (review round 4, PKG-r4-1-4; review round 5, PKG-r5-2-0: a failed run refused before its first
  copy, or stopped at a copy with nothing imported, moved no row, and its second run needs that PASS too) - and after
  such a failure every later run under this declaration too, whatever the run before it did: act_r41.sh reads every
  failed cms-facts receipt of the revision under this declaration (its door's path and full sha256), never one under
  another, whose rows a new version's baseline holds, so its PASS is required (review round 6, PKG-r6-0-0, PKG-r6-1-0,
  PKG-r6-2-1); pre_app_r41.sh after cms-facts.
- pre_app_r41.sh (not a phase): read-only; PRE-APP PASS, pending exactly studio.0030_workspace_added_specialties and
  studio.0031_codinground_specialty_check, the rows cms-facts moved exactly as the first table names them, the serving
  pair release 4's (its web on 127.0.0.1:9150), quillmd-cpt the declared STAGE_9150 and both declared stages the
  revision's own renders, the database container the declared one, no test copy (cptg-*) running.
- app: migrate applies 0030 and 0031 alone (one attempt); the web switched 9150 to 9151 blue/green (S1 to S6), the
  worker replaced (S4); every container started with the six feature settings above, `CPT_STUDIO_BILLING=off` and
  `CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`; app's clinical counts equal the reading it ran on; its receipt names release 4's
  pair as the one it replaced.
- passages, license-note, verify: as release 4 (license-note changes no row: it rewrites only a reference_source row
  holding the old note, md5 7d5648201e426fff664b4002f5106fc4 - the reading holds 0, expected 0 -
  and cms-facts writes the revision's notes).
- provision-vascular-surgery-vein, then provision-bariatrics-weight-loss (after license-note and the newest verify, each
  once, under app's declaration): each the category, the workspace, the owner (a usable password, to be changed at the
  first sign-in) and the review agent (a usable password, not flagged), their memberships, and one account.provisioned
  audit event per account; the receipt's accounts both "created", reset_passwords false.
- billing-grant: none (billing off: act_r41.sh refuses it).

**Database deltas before app (cms-facts), against the baseline:**

    reference_sources 2 9
    reference_facts 34665 81516
    reference_source cms-mue-practitioner-2026q1 cms-mue-practitioner 2026-Q1 15060 <missing> 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q2 cms-mue-practitioner 2026-Q2 15095 <missing> 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-mue-practitioner-2026q3 cms-mue-practitioner 2026-Q3 15162 <missing> 40a09bcd128dd18569a0a01e4fc4cffe
    reference_source cms-hcpcs-modifiers-january2026 cms-hcpcs-modifiers January-2026 383 <missing> 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-april2026 cms-hcpcs-modifiers April-2026 383 <missing> 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-july2026 cms-hcpcs-modifiers July-2026 384 <missing> 4d9481543fdc85850afd0a70ad8ab258
    reference_source cms-hcpcs-modifiers-october2026 cms-hcpcs-modifiers October-2026 384 <missing> 4d9481543fdc85850afd0a70ad8ab258

The rows cms-facts moves are these and no other: pre_app_r41.sh judges them with baseline_compare_r41.py's third argument
(each declared row in both directions; any row not named a difference, as before), so a missing, extra or otherwise
loaded source is a PRE-APP STOP. The numbers are measured on the rehearsal's cms_facts step against the same eight files
(PLACEHOLDERS.md).

**Database deltas against the reading app ran on:**

    studio_migrations 29 31
    studio_migration_last 0029_r4_billing 0031_codinground_specialty_check
    r41_column studio_workspace.added_specialties absent present
    r41_column studio_codinground.specialty_check absent present
    r41_column_set studio_workspace.added_specialties <missing> 0
    r41_column_set studio_codinground.specialty_check <missing> 0
    categories 3 5
    workspaces 3 5
    users 12 16
    table_rows studio_user 12 16
    memberships 10 14
    audit_event account.provisioned 7 11
    category bariatrics-weight-loss fable-coding@1 <missing> present
    category vascular-surgery-vein fable-coding@1 <missing> present
    workspace bariatrics-weight-loss Bariatrics_(weight_loss) <missing> present
    workspace vascular-surgery-vein Vascular_surgery_(vein) <missing> present
    member owner-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) owner <missing> t
    member review-agent-bariatrics bariatrics-weight-loss Bariatrics_(weight_loss) reviewer <missing> t
    member owner-vein vascular-surgery-vein Vascular_surgery_(vein) owner <missing> t
    member review-agent-vein vascular-surgery-vein Vascular_surgery_(vein) reviewer <missing> t
    account owner-bariatrics human t owner <missing> t
    account review-agent-bariatrics agent t reviewer <missing> t
    account owner-vein human t owner <missing> t
    account review-agent-vein agent t reviewer <missing> t
    r41_password_set owner-vein absent usable
    r41_password_set review-agent-vein absent usable
    r41_password_set owner-bariatrics absent usable
    r41_password_set review-agent-bariatrics absent usable
    r41_password_change owner-vein absent t
    r41_password_change review-agent-vein absent f
    r41_password_change owner-bariatrics absent t
    r41_password_change review-agent-bariatrics absent f

The rows set aside are the comparison's (baseline_compare_r41.py's, release 4's word for word) and, in the post-check
alone, release 4's r4_table studio_billingaccount (judged instead: exactly 0 with billing off) and release 4.1's
password_hashes_digest - a digest over every account's password hash, which the four random hashes the provisioning
writes move by an amount nobody can declare - judged instead by r41_password_others (every other account's hash, read
before app and after the act, equal) and the four accounts' rows above. Nothing is subtracted: the post-check runs before
the live check's two uploads, and no document may be made since the reading app ran on (its made-since count 0).
audit_events moves by its declared parts alone - account.provisioned, one per account - and is never declared itself (the post-check refuses a declared total). The post-check also holds release
4.1's own rows to the shape a correct install must have whatever this table says (the two columns present and empty, the
four accounts as above, every other hash unchanged): a value in either column after app - a member's document coded
since app - stops it, judged by hand.

**Clinical counts:** identical - app's counted encounters, encounters coded, jobs by kind and state, runs by purpose and
state, unknown outcomes, sends in flight, standing holds and the four tables of the coding build equal the reading app ran
on (read after app by post_check_r41.sh, against the reading app ran on; at the declared baseline: encounters 227, coded 138); at the post-check every clinical row
equals that reading. The live check's two uploads come after it and are judged by walk_check_r41.sh uploads alone:
exactly those two documents made since the post-check, both in the vein practice by its review agent, the stop document
stopped before coding (its first round failed, kind specialty, its record's outcome other, no coder run) and the walk
document coded; no billing row of any kind.

## After the install: the live check (ordinary use, not a phase)

1. The scan: `python3 -I -B -X pycache_prefix=/home/claude/cpt-r41-20261204/release/act/no-pycache <act
   checkout>/cpt-studio/ops/scan_customer.py --base-url https://cpt.quillmd.com --credentials <the GI agent's flat
   credentials> --out <a new folder>` (GET only, opening no document: never --all or --encounter; no bytecode beside
   it read or written), its result pass.
2. post_check_r41.sh (no sooner than ten minutes after S1 and after S4; it needs the scan's member.list row since S4).
3. The vein walk, from the act checkout's cpt-studio/, only on its document's own passed paid entry and the
   post-check's passing log:
   `DECL_FILE=/opt/meddoc-pro/.worktrees/cpt-r41-act-20261205/docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md
   python3 -I /home/claude/cpt-r41-20261204/release/walk_paid_r41.py 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 <the
   walk's document under a neutral name> && [ "$(tail -n 1
   /home/claude/cpt-r41-20261204/release/act/post-check-r41-<stamp>.log)" = 'post-check exit 0' ] && mkdir -m 700
   /home/claude/cpt-r41-20261204/release/act/vein-walk-r41 && node ops/walk.cjs --allow-live-provider --hold-answers
   --workspace 'Vascular surgery (vein)' --base-url https://cpt.quillmd.com --credentials <the vein agent's flat
   credentials> --docs <the walk's document under a neutral name> --out
   /home/claude/cpt-r41-20261204/release/act/vein-walk-r41` (walk_paid_r41.py: the file the document live_check_r41.py
   pins - vn-11, unless RUNBOOK-r41.md item 4 re-derived it - and its own paid entry passed at this revision in the vein
   practice under the vein bar, else WALK PAID STOP and nothing walked: review round 4, PKG-r4-3-2; the gate runs only as
   the package's own file and only as this declaration binds it - its revision and, in "The package as run", the gate
   and live_check_r41.py at their digests - else exit 2 before any ledger is read: review round 5, PKG-r5-0-0; <stamp>
   the passing log's, item 2's - the one the live check's --post-check-log and the walk check's POST_CHECK_LOG take: a
   log not ending so makes no folder and walks nothing, for the walk's document would stop the post-check for good:
   review round 3, PKG-r3-2-1; flat_credentials_r41.py makes the flat credentials from the installer's document) - one
   short vein document, coded, approved, its Excel and PDF downloaded. It runs once under this declaration: a walk that
   fails after its upload is STOP AND JUDGE (Stop conditions), never walked again - a second walk is a second paid send
   and a second document, neither declared; mkdir refuses its folder once made (RUNBOOK-r41.md 11.8; review round 2,
   PKG-r2-0-9, PKG-r2-2-2).
4. `python3 -I /home/claude/cpt-r41-20261204/release/live_check_r41.py --tree <act checkout>/cpt-studio --revision
   340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 --customer-credentials <the GI agent's flat credentials> --encounter 6c450473-ceb7-4f06-8660-d5794a3cb777
   --billing off --scan-evidence <the scan's folder>/scan-evidence.json --practice-credentials
   vascular-surgery-vein=<file> --practice-credentials bariatrics-weight-loss=<file> --stop-document <gi-01.txt>
   --walk-evidence /home/claude/cpt-r41-20261204/release/act/vein-walk-r41/evidence.json --walk-document <its document id>
   --post-check-log <the passing post-check log> --out <a new evidence folder>`: the AMA line, the new practices signing
   in, release 4's client answered 409, the
   Excel download of the approved report, the stop document uploaded to the vein practice and stopped before coding
   naming Gastroenterology, nothing charged, the agent's choice answered 409 (only a person at the practice can choose).
5. `DECL_FILE=/opt/meddoc-pro/.worktrees/cpt-r41-act-20261205/docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md
   POST_CHECK_LOG=<the log> bash /home/claude/cpt-r41-20261204/release/walk_check_r41.sh uploads <stop id> <walk id>`:
   WALK UPLOADS OK (DECL_FILE by its absolute path: review round 2, PKG-r2-0-7). Then the owner is told, in one line,
   that the install's checks are finished but the first hour's reading (The access log, below: until S3 + 1 h a 5xx of
   the new web, his and the members' requests among them, can still decide the switch-back) and that "Live check
   document A" may now be answered (RUNBOOK-r41.md 11.8; review round 3, PKG-r3-3-4).

Evidence by path only, never a document's text.

## The access log, the hour before against the hour after

access_report_r41.sh act once S3 + 1 h has passed: any 5xx of release 4.1's web in its first hour to a request but
/health/ is STOP AND JUDGE; release 4.1's routes (specialties, not-coded among them) print as their templates.

## Then: the owner's own look (class c): not asked at this install (D458)

Class (c): not asked, D458. (D558 and D390 (f) say a new specialty goes live after the owner's approval of its paid
results; the owner's later "Run to release" (D632, which the lead recorded as covering the install) and D458 say ask no
questions. This act follows D632 and D458 and records it here; D639 (1) puts the telling in the approval's place: the
paid pairs gate, and their results (the paid checks under Measured before this declaration) are told to him in
RUNBOOK-r41.md item 5's message, not asked (review round 3, PKG-r3-3-2); a lead who decides to ask changes this
paragraph and tests/t_docs_r41.py's class (c) row together.)

## Must not change

Every clinical row until the live check's two uploads; the existing accounts, memberships, workspaces, password hashes
(r41_password_others) and operator grants; release 3's ICD-10-CM releases and codes; release 4's five billing tables (0
rows each: billing off); the database container and its limits (memory.swap.max 0 and memory.max 536870912);
/etc/cpt-studio/ beyond the two owners' initial-credentials files the provisioning writes; the co-tenants' answers and
app.quillmd.com; every other nginx vhost; deploy/ (byte-identical); every image (release 4's cpt-studio:10120c4399f6, the
switch-back's, kept).

## Validation per phase

Each phase's receipt read before the next (receipt.py, phase.sh); pre_app_r41.sh's PRE-APP PASS before app; verify ends
ok with the serving pair's billing in one mode (it reads no feature setting; its summary names billing off); the
post-check (the six settings and billing off in app's receipt, the web and the worker; exit 0 only when every part
passes, two-directional); the live check's summary; WALK UPLOADS OK; the access report after S3 + 1 h.

## Rollback per phase, and its limits

- Before app: nothing to roll back but the converter (as release 4's act) and the imported CMS sources and copied
  archives, which release 4 ignores (its CMS_FACTS was off; the archives are files no release 4 code reads).
- From app on: act_r41.sh switch-back (`--billing off`) puts release 4's pair back on 9150 with the current installer's
  six settings. The columns 0030 and 0031 stay (nothing removes them; release 4's code never names them and its inserts
  leave them NULL): the rehearsal proved release 4 runs with them present (`back: 6 gate(s) passed, 0 failed` (08:25:27Z) with `GATE PASS X4` (08:25:05Z; rehearsal-2's logs/rehearsal.log)). Its limits,
  declared:
  1. Release 4 runs with the six settings, so its dormant CMS facts code runs as checker over the imported facts.
  2. A document the specialty check stopped (other_specialty, not_coded) is handed back as release 4 knows it: it shows
     "Could not finish" with Retry, beside release 4.1's own sentence word for word (its round's error, which the
     switch-back never changes: ops/INSTALL.md's "the page beside it still reads this release's sentence") - a stopped
     one's tells the member to choose "Code it" or "Don't code it", buttons release 4 does not have, and a not-coded
     one's reads "It is never charged. To code it, upload it again." beside that Retry (review round 5, PKG-r5-3-0); any
     member who can review (an owner or a reviewer: release 4's Retry refuses a viewer), the agent or an operator can
     Retry it, and it is coded unchecked (billing off: nothing charged). Immediately before each run of switch-back (a
     rerun after a refusal reads them again: review round 4, PKG-r4-3-4) the documents in both states are counted and
     named (studio_encounter.state read-only: states, practices and ids; RUNBOOK-r41.md item 12), and the decision that
     orders it names both counts and that file (ops/INSTALL.md: the switch-back's declaration counts them); the live
     check's stop document is one of them. After it, the switch-back receipt's states_put_back names each moved to
     failed.
  3. A stored Excel export makes release 4's own scan fail customer.contract.<id> with exactly one difference: its
     reason reads `1 difference(s)` naming `$.reports[<n>].fmt: "xlsx" is not one of txt|csv|pdf`, on a document listed
     before the switch as holding an Excel export (RUNBOOK-r41.md item 12) - seen only by release 4's scan run as the vein
     agent with --encounter <the vein walk's document id> (item 12's command; a scan opening no document, or another
     practice's agent, cannot show it: review round 4, PKG-r4-0-0); a second difference, a document not listed, or any
     other failed check is a finding, and a listed document the scan does not open is named as not scanned.
  4. A customer page open on release 4.1's build (its client customer-2026-12-03) is answered 409 by release 4 on its next
     request and asks to reload - the same notice and Reload button - and waits for the click (it never reloads itself);
     the reload opens release 4's page (review round 4, PKG-r4-3-5). Its "Don't code it" pressed before any other
     request - a route release 4 does not have - is answered 404 and shows "Not found, or not in your workspace."
     instead, nothing changed (its page maps a 404 to the reload notice for the search alone: review round 5, beside
     PKG-r5-0-1).
  5. The two practices and four accounts stay; under release 4: the vein agent's session made under release 4.1 read both its documents 200 as failed (x1 and x2 through release 4's client customer-2026-11-30: GATE PASS 08:25:22Z and 08:25:23Z) and its Retry of x1 got 201 (08:25:26Z; queued, and in the again step release 4.1's backstop stopped it again - other_specialty 2 specialty other repeated, 0 runs since the forward's start); a fresh sign-in, the list and the bariatrics agent not rehearsed - the declared limit (what the rehearsal's back
     step measures: the vein agent's session made under release 4.1 reads both its documents as failed and its Retry is
     accepted under release 4; a fresh sign-in, the list and the bariatrics agent are not rehearsed, and are declared so).
  6. Release 4 has no Excel download and no specialty check, and gives its coder neither accuracy-41's radiology S&I
     sentence nor the official ICD-10 text: each is off live until release 4.1 serves again (the CMS facts stay on:
     limit 1; review round 2, PKG-r2-0-6).
- If switch-back refuses with "<n> encounter(s): unknown ...; nothing was started or stopped" (an unknown coding run left
  since the install), release 4.1 serves until it is cleared: only an operator's reconcile clears it, and the only
  standing operator is the owner's platform-operator account (password and passkey) - the lead cannot reconcile and tries
  no other way. The owner is told in one line, and the switch-back runs again once he has, on the counts read again
  immediately before it and a new decision naming them (RUNBOOK-r41.md item 12; review round 4, PKG-r4-3-4).
- An app that does not end exit 0 (its -next, parked-worker or exit 124/137 layouts): no switch-back (it needs app's
  receipt); let nobody reload nginx and start no worker by hand; the database judged row by row first; then this
  revision's rollback-app by hand through the door: `(cd /opt/meddoc-pro/.worktrees/cpt-r41-act-20261205 &&
  RULED_ACT_MAX_SECS=9000 bash scripts/run-ruled-mutation.sh --declaration
  docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md -- python3 -I -B cpt-studio/ops/install.py --phase
  rollback-app --revision 340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6 --receipts /home/claude/cpt-studio-install-20261023)` (act_r41.sh refuses
  rollback-app). Killed inside S3 with the vhost naming 9151, STAGE_9150 is put back first. 0030 and 0031 stay applied.
  The act then ends, and the owner is told in one line.

## Known limits

- The specialty check's limits as told (TOLD 3's, TOLD 10's) and the build's own (BUILD.md of the specialty check).
- A surgical note in a Gastroenterology practice may stop before coding for a person to choose Code it or Don't code it
  (D664): Gastroenterology's described work names the gallbladder and bile ducts and no operation, and CPT Studio has no
  general surgery, so the check may be unsure (GI-210, a cholecystectomy, stopped after three reads in the paid checks)
  or read the note as work not the practice's. 11 of the owner's own 40 GI cases (D525) were coded with surgical-range CPT
  codes in his recorded run (D664's count by code range, a gastrostomy-tube change among them; 6 more are anorectal or
  other procedures). Nothing is coded wrongly or charged by it; the unsure path told to the owner, the other only in
  general (TOLD 3's limit), with a proposal for 4.2 (Gastroenterology naming the GI and gallbladder operations, or a
  General surgery specialty).
- Any write between the reading app ran on and the post-check - an owner's first sign-in to a new practice (its forced
  password change: an audit row and a security event), a member's download, approval or rejection, Retry or upload, a
  document coded (the specialty check writes its record and its reads are runs of purposes the comparison's coding
  lists do not carry) - stops the post-check for good, and the live check takes only a passing post-check log:
  RUNBOOK-r41.md item 5 tells him and every member to stay off CPT Studio from the time it names, before the window
  (item 8's reading taken no sooner), until he is told the install is finished (11.8's last line, or item 12's last
  bullet on any other ending; review round 2, PKG-r2-3-0; review round 3, PKG-r3-3-1, PKG-r3-3-0).
- The paid checks ran on a test copy, not on live; the live check's walk is one short vein document.
- "Code it" (a person's Retry of a stopped document: jobs.retry and specialty.code_it, in the changed coding path) is
  pressed before live by the revision's suite alone (tests/test_specialty_check.py ChoiceTests,
  tests/test_specialty_money.py): not by the rehearsal (its one person's choice, "Don't code it", is made by its writer),
  the paid checks (agents only) or the live check (the agent's choice refused, TOLD 6). The first "Code it" on the
  installed image is a member's; with billing off it charges nothing.
- "Don't code it" through its route as a person (POST /api/encounters/<id>/not-coded) is likewise pressed before live
  by the revision's suite alone (tests/test_specialty_check.py ChoiceTests, tests/test_specialty_money.py): the
  rehearsal makes it by its writer, specialty.leave, as the vein owner and presses the route only as the review agent
  (409), and the live check presses it only as the agent (409, TOLD 6). The first "Don't code it" through the route on
  the installed image is a member's - the owner's own on "Live check document A", unless another member's comes first
  after WALK UPLOADS OK (RUNBOOK-r41.md 11.8); it is final and moves no money (review round 3, PKG-r3-3-5).
- The CMS facts lapse for dates of service from 2027-01-01 (the revision's ops/INSTALL.md, "What covers dates of service
  from 2027-01-01"): the eight pinned files' windows end 2026-12-31, so a round dated on or after 2027-01-01 keeps no
  source and its checker is sent exactly the request a round made with CMS_FACTS off is sent, with no warning in the
  round - for every payer, the HCPCS Level II modifiers included - until a later release pins CMS's 2027-Q1 practitioner
  MUE table and January 2027 Alpha-Numeric HCPCS file and imports them under its own declaration.

## What is not claimed

That billing works (off); that the NCCI PTP edits are present (not fetched: D503); that every vein or bariatrics document
codes right (the documents PAID_CHECKS_RESULT names were paid for); that release 4 after a switch-back behaves exactly as release 4 did (its limits
above).

## Stop conditions

Any refusal of act_r41.sh, PRE-APP STOP, any non-200 sample in app's availability record (S1 to the end of S5), judged
and recorded before passages and so before either provisioning (RUNBOOK-r41.md 11.5: release 3's stop, kept from
release 4; act_r41.sh refuses passages until the lead's recorded judgment: review round 2, PKG-r2-0-2), a post-check
UNEXPECTED, a vein walk that did not pass (it runs once: RUNBOOK-r41.md 11.8; PKG-r2-2-2), a live check or walk check
STOP, a 5xx of the new web in its first hour: stop, judge, and decide the switch-back by the rollback above. A post-check
UNEXPECTED whose every row a member's own use wrote after app (its audit listing names a member, never an act: a first
sign-in's password change, a download, a decision, a Retry) is judged by hand and recorded with those rows by id; it is
no switch-back by itself, and the live check and the walk check, which take only a passing post-check log, are then
named in the act's report as not run under this declaration (review round 2, PKG-r2-3-0). A live check whose only failed
rows are the vein walk's four Excel checks, the walk's approve skipped (no line READY: the model left the walk
document's line needing review, or its question held - the run-to-run variation PAID-CHECKS.md names - so the walk
approved nothing and made no Excel file), is judged by hand and recorded: the Excel download named in the act's report
as not shown on live (its making is the revision's suite's, SUITE_RESULT), every other live check run and recorded, the
walk check's uploads mode run on its stop document; it is no switch-back by itself (review round 6, PKG-r6-3-0: the four
were judged before any request, so such a walk stopped every live check, the walk never run again). A post-check that
names app's availability record judged before passages - the lead's judgment act_r41.sh wrote into passages' log, its
decision file unchanged since - does not stop on that record; it stops on it only when the receipt reads other numbers
or the decision file has changed (review round 3, PKG-r3-1-0). Whatever ends the act without RUNBOOK-r41.md 11.8's line -
such a stop judged with no switch-back among them - the owner is told in one line that CPT Studio is his and the
members' to use again (RUNBOOK-r41.md item 12's last bullet; review round 3, PKG-r3-3-0). A difference not in this
declaration is the finding, whatever its explanation.

The owner objecting (RUNBOOK-r41.md item 5; his replies: 2026-12-05T16:20:51Z "ok so we are live yeah?" - a question, neither acceptance nor refusal, answered at 16:21:09Z in a message that was the last of its turn (not live yet; the window then 21:30Z to 01:00Z, stay off from 19:45Z); 2026-12-05T16:21:51Z "why dont you run right nos forninstsllation?" - a question asking to install now, no objection to a told item, answered at 16:23:42Z in a message that was the last of its turn, which moved the window earlier (D667: stay off from 16:30Z, 08:30 Pacific; the install from about 18:30Z, 10:30 Pacific; finished about 20:30Z, 12:30 Pacific); no objection to a told item (/home/claude/cpt-r41-20261204/decl/OWNER-REPLY.md; each time the message's own, from the session transcript)): an objection to a told item before this commit -
the act does not start under this declaration, his words recorded; after it, the act stops before the next phase up to
app; after app has started, app is not undone - it opens the incident path, the lead deciding the switch-back before the
live check.

Before the commit: the final full suite not passing whole on the revision's tree (SUITE_RESULT), the walk's browser
tests not as BROWSER_GATE states, the revision's runs not all success in both views (CI_CITATION), a paid pair failed
with a judgment naming the class rule (PAID-CHECKS.md; review round 4, PKG-r4-3-1), or a rehearsal not
passed whole (REHEARSAL_RESULT, REHEARSAL_BACK_RESULT: each automated step exit 0, `all`'s REHEARSAL PASS and every
GATE line a PASS, the load lines m, s, b and f every sample 200, RUNBOOK-r41.md item 3; a failed gate is never a
declared limit: review round 2, PKG-r2-0-1; review round 5, PKG-r5-1-1): this
declaration is not committed.

Every run of the preflight health check is report-only: a QuillMD container it reads unhealthy, or a host answering
502/503/504, is a stop decided by hand. The installer's preflight or verify refusing a uid 10150 task outside CPT Studio:
the test copies taken down, then a preflight or verify again under a new TAG (RUNBOOK-r41.md items 10, 11.1, 11.5).

The window's end (Saturday 2026-12-05 18:30Z to 21:30Z (Saturday 5 December 10:30 to 13:30 Pacific, PST), told to the owner): no changing phase up to app starts after it, a WAIT or a continuation
included; the act then ends under this declaration and a new declaration names another hour, told to him in a one-line
message of its own, the last of its turn; switch-back and rollback-app excepted. Once app has ended exit 0, the phases
after it are completed whatever the hour.
