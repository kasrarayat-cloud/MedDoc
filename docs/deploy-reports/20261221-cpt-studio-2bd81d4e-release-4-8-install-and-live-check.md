# CPT Studio release 4.8 (09dee0ef3f3b to 2bd81d4e443f): the anesthesia category and the model words, installed live on 2026-12-21 - the ninth CMS facts file loaded, the anesthesia practice provisioned, the post-check exact, the live check 76 of 76 and the first hour

**Outcome.** Release 4.8 was installed on 2026-12-21 in its told window (12:00-14:00 UTC). It ran under one declaration
and went through the ruled-act door, each phase's receipt read before the next. It brings:

- **the anesthesia category** (the owner's D960; rulings R1 to R3). A new practice, Anesthesia, has its owner
  `owner-anesthesia` (a person: the first password stays root-only on the host and is changed at the first sign-in,
  within 72 hours) and its review agent `review-agent-anesthesia`. An anesthesia record is coded from the anesthesia
  record: each line's minutes (never time units) and anesthesia details, and CMS's base units on a Medicare claim. The
  first round always asks who performed, directed or supervised, so an anesthesia document takes two coding rounds. An
  anesthesia practice stands alone. Before app, the cms-facts phase loaded the ninth pinned CMS facts file, CMS's
  anesthesia base units (2022, 276 rows).
- **the model words** (D1148), to every practice. Every field the coding review or the note writer writes passes the
  vendor-name filter, and the practice export's audit trail leaves out the vendor and model ids CPT Studio recorded.
  This is display and export only: no request moved.

The release is PR #1591, merged as `2bd81d4e`; the model words (PR #1590) reached main before it. The blue/green switch
ran from 9150 to 9151 at 12:36:24Z. 302 availability samples were taken during it, and every one answered 200. No
migration ran, as declared. Billing stayed off, Dictation stayed on with both modes live, and the clinical counts did not
move. The post-check ended exit 0 with 0 unexpected differences: each of the provisioning's seventeen declared rows moved
exactly as declared, and nothing else moved but the set-aside rows. The live check ran as packaged and passed 76 of 76.
It opened no document and sent nothing new. The install made no AI call. The access report at S3 + 1 h found no 5xx
from the new web in its first hour.

**Nothing in the act departed from the declaration.** Around it, the following are set out under Deviations and
findings:

- main's cpt-studio run on the revision failed one test on a flake older than 4.8, and passed when re-run on the same SHA;
- one package mutant (D-PAIDFILL) could not apply, so the lead re-aimed it by hand and it was killed;
- the fill's verifier passed 32 of 33 values, and the lead made five repairs before item 8;
- the quiet window stopped the other lanes rather than waiting for them. One waiting script of the cost lane survived the
  stop and was found after the act. It ran no test (D1237 point 1);
- the lead's record wrote "the owner told" before the install-finished line was sent, and later gave that line's time as
  about 12:52Z; its record says 12:49:52Z (D1237 points 2 and 3).

## The revision, the declaration and the citations

- **The revision** is `2bd81d4e443fe11c94ce268a8e86b14b10db56f1`. It is the merge of PR #1591
  (`feat/cpt-anesthesia-20261217`, final head `a9e443e81c04`) on `main` at 2026-12-21T07:08:14Z, made by
  `scripts/merge-pr.sh` (D1228).
  - Its parents are `78d6f6b0` (PR #1590's merge, the model words) and `a9e443e8`.
  - Its tree `afa60f27` is the final head's.
  - From release 4.7's revision `09dee0ef` it changes 95 files (+31,362 -552), 91 of them under cpt-studio/ (+29,864
    -552). That is four first-parent merges: #1588 and #1589 (release 4.7's declaration and act report), #1590 (the
    model words) and #1591 (anesthesia). No migration file, requirements file, Dockerfile or deploy/ file moved (D1230
    point 3; the held check's first line names the same four merges).
  - `repoint_r48.py` moved the package to it at 07:10:19Z (`release/REPOINT-RECORD-20261221T071019Z.md`, sha256
    `73f8c19e572d23d5`; `release_r48.json` re-derived, `3054cbe4bc424818`; D1228 point 3).
- **Its citation on `main`** was read at 11:38:38Z by full sha and by branch (`lead/ci-2bd81d4e.txt`, sha256
  `58c8e3441585836c`). Both views showed the same three runs, each `completed/success`, and nothing in flight on main:
  - CI `50748648220` (07:08:20Z-07:30:43Z);
  - secrets-scan `50748648018` (07:08:20Z-07:09:02Z);
  - cpt-studio `50748648267`. Its attempt 1 (07:08:20Z-08:56:10Z) failed one test of 6,439
    (`tests.test_bulk_flow.AgreedTests.test_reads_a_and_b_agreeing_settle_the_document_and_start_round_1`). Its log,
    `lead/ci/run-50748648267-failed.log`, holds one FAIL line and no ERROR line. Its attempt 2 (09:52:44Z-11:36:45Z)
    passed (D1232, D1234).
- **The full suite** ran at `5f15d30f` from 02:21:24Z to 07:06:04Z, on slot 1. Its cpt-studio/ outside the tests is the
  revision's byte for byte. The revision differs from it only in F3's ten test files (re-run by their targeted runs,
  D1224) and release 4.7's two documents (D1228 point 1):
  - Django: 274 of 274 modules exit 0;
  - test_web_process: 36 OK;
  - ops: 1,508 OK (2 skipped);
  - verification: 58 OK;
  - node: app 328, billing 105, dictation 258 and bulk 428; test_walk 180 of 180 with Playwright and 124 of 138 as CI
    runs it (14 skipped);
  - the browser gate: 12 of 12;
  - the CI script's own checks: 20 PASS, 0 FAIL. pip_audit was not run locally (no network); CI runs it.
- **The package's own tests at the revision** ran from 07:10:31Z to 07:26:43Z, nothing beside them: 19 of 19 exit 0,
  1,836 of 1,836 checks, summary `5528b343f8f63882` (PACKAGE_TESTS_RESULT; D1230 point 1). The mutation batch on the
  revision followed from 07:27:16Z: controls 24 of 24, and 157 of 158 mutants killed by their own check, each restored
  sha256-equal, every package file unchanged by the run (summary `8c8dc4f48668c733`). The 158th, D-PAIDFILL, was
  re-aimed by hand and killed: see Deviations.
- **The rehearsal of record** passed at the revision, 08:42:33Z-08:49:22Z, exit 0 (`rehearsal-1/RESULT.md`, sha256
  `a6c96e5f94a8fa39`; D1231):
  - REHEARSAL PASS, with 71 GATE PASS in the harness log, 1 in rehearsal.log and 0 GATE FAIL;
  - its steps: live0 13, forward 23 (the cms-facts gate added), bulk 8, back 15, again 12;
  - the load lines m 15, s 94, b 115 and f 213, every sample 200;
  - ACT_MINUTES 3 (128 s), the pip layer cached;
  - ROWS_BASE_UNITS 276 and NOTE_MD5_BASE_UNITS `40a09bcd128dd18569a0a01e4fc4cffe`, the two figures the cms-facts table
    declares;
  - the provisioning is not rehearsed (D1204 (2); the declaration's Known limits).
- **The paid tests** that carry the release are anesthesia's (PAID_CHECKS_RESULT; PAID-CHECKS.md filled in place,
  D1225). Pairs A, B, D, C, E and F PASS. G failed on c13h's labor-epidural time and was repaired by S8. The re-test of
  G and E at the merged head `5ac78f95` PASSES ($10.288632 of $14, D1200). The model words carry no paid test (D1168).
  The carry to the revision rests on the request pins, byte-identical from `5ac78f95` to the final head (D1225 point 3).
  The figures are under The cost.
- **The held check** (09:54:12Z; `act/held-check-20261221T095412Z.txt`, 61 lines, stderr empty) read `possibly held: 4`:
  the 2026-11-29 QuillMD front page and the database swap-limit restores of 2026-11-30, 12-02 and 12-05. None names a
  full revision. Each was judged NOT HELD for releases 4.3's to 4.7's reasons: this range's installer change names no
  QUILLMD_VHOST, db_cgroup or swap line (D1232 point 3).
- **Before the act, the owner was told** in one message, the last of its turn, at 08:51:52Z (transcript line 3569; see
  The told messages). It said:
  - what installs: the anesthesia practice and its two accounts, the first password root-only and changed within 72
    hours, two rounds a document, a practice standing alone; and the model words in every practice;
  - when: Monday 21 December 2026, 12:00-14:00 UTC (04:00-06:00 Pacific), about 3 minutes, the site online;
  - the stay-off from 10:30 UTC until told the install finished, and the one reload;
  - the money: nothing new paid at install, billing off, $1.86 to $2.57 an anesthesia document on the paid copies, the
    anesthesia paid tests about $39 in all, and the live check sends no AI request;
  - unchanged: synthetic uploads only, and no live walk;
  - the switch-back's limits;
  - that he alone gives the anesthesia owner's first sign-in within 72 hours: no key, no login handed over, no money and
    no deletion.

  It is kept at `pending/told-r48/told-1.md`. He sent no reply before the commit (OWNER_REPLY "none"), and none since:
  the transcript holds two typed messages of his in this session, at lines 12 and 693, both before it.
- **Item 8's reading** (`baseline_r48.sh`, read_at 11:38:58Z, exit 0, 474 lines, stderr empty, the swap limit held)
  became the declaration's Baseline block. Also from item 8 (`lead/item8-run-20261221T113855Z.console`, ITEM 8 PASS):
  - the dry checkout `/opt/meddoc-pro/.worktrees/cpt-r48-act-20261221-dry`, at origin/main, which is the revision;
  - against the before-told reading (08:50:10Z), only the self-moving rows moved: read_at, the last audit row's age, the
    connection ages, and `studio_securityevent` and `dictation.sweep`, +336 each (D1234 point 3; compared again for this
    report). Nobody used the site in the stay-off;
  - MAIN_DIFF reading 1 at 11:39:01Z read `diff rc` 0, EQUAL, with origin/main the revision;
  - the owner's replies since the told message: 0;
  - the fill 56 of 56, its Baseline block the reading byte for byte, its tables 3 and 17 rows;
  - the dry pre-app (TAG `item8-dry-113856`, on the rehearsal's image) read PRE-APP PASS;
  - DECLARATION PRECHECK PASS and DECLARATION ACT CHECKS PASS.
- **The declaration** is `docs/foundation/mutations/20261221-cpt-studio-release-4-8-install.md` (978 lines, 89,075
  bytes, sha256 `3d7ea76fd0d8212a`).
  - It was committed as `936e1554` at 11:40:06Z on `docs/cpt-r48-declaration-20261221`, with the revision as its
    parent: one file, byte for byte the filled file. It was pushed with a declared typecheck skip (one markdown file;
    `lead/push-typecheck-reason.txt`).
  - PR #1592 was opened through REST. Its body read back equal but for GitHub's trailing newline. Its runs ended green
    in both views: secrets-scan `50792630668` and CI `50792630745` (D1234 point 4).
  - MAIN_DIFF reading 2 at 12:09:01Z read EQUAL. `scripts/merge-pr.sh 1592` then merged it at 12:09:19Z as
    `73928e0aea45485235ba7224878b456ef6c7fa0c`. Its parents are the revision and `936e1554`, and its tree is
    `936e1554`'s: the declaration alone.
  - MAIN_DIFF reading 3 at 12:09:30Z, against the merge commit, read EQUAL.
  - The merge commit's runs were read by full sha and by branch, the same in both, before the first phase: secrets-scan
    `50797372591` (success, 12:09:59Z) and CI `50797372491` (success, 12:32:24Z), with nothing in flight on main
    (transcript line 5503, 12:32:35Z). cpt-studio did not trigger, because docs/foundation/mutations is outside its
    paths.
  - At every phase the door read the declaration tracked, unmodified and committed as `936e1554` at 11:40:06Z (each act
    log's gate lines).
- **The act checkout** is `/opt/meddoc-pro/.worktrees/cpt-r48-act-20261221`, detached at `73928e0a` (every receipt's
  tree head). Its declaration is byte for byte the committed one. It holds three 0600 files made by the runbook's own
  readers:
  - `DECLARED_BASELINE.txt`, byte for byte item 8's reading (474 lines, sha256 `08947732f16bbb78`);
  - `BEFORE_APP_DELTAS.txt`, the cms-facts table's 3 rows (`7eacb33f44d77354`);
  - `EXPECTED.txt`, the provisioning table's 17 rows (`ed9d136771267cdb`).

## The window (2026-12-21, 12:00-14:00Z) and the quiet lanes

- **12:09:56Z-12:10:29Z, the other lanes stopped.** RUNBOOK-r48.md item 10 opens the window with no other lane's
  workflow, test copy or paid test running and both suite slots free (D1234 point 5). The lead stopped:
  - the cost lane's product workflow `wf_b15aea97-968` (item 4 done at `5736e097`, item 1 in progress) and its detached
    measure suite on slot 2, with one run queued for slot 2;
  - the section reader's paid-copy builder `wf_ba6a4315-2dd` and its detached mutant batch (on copies);
  - the section reader's full suite on slot 1 (phases 1-5 green; stopped in its browser phase).

  The two workflows were stopped first. Then four process groups were sent TERM, and one of them needed KILL. Slots 1 and
  2 then read free. Nothing was stopped mid-edit of a source file: the mutants ran on copies and the suites only read.
  Release 4.7's scratch reap had ended by itself at 09:53:30Z ("files left: 184", the kept set verified), so nothing
  needed pausing. **One process group was missed** (DECISIONS D1237 point 1): the cost lane's `build/measure/chain-2.sh`, a script that only waited for its stopped chain-1, matched none of the runner names the check looked for; it lived through the act and was stopped at 12:48:01Z. It ran no test, used no slot or database and touched nothing of live.
- **12:11:35Z, the preflight health check, report-only:** yellow (FIX-AND-GO) for disk at 84% (92G free) and 16.32 GB of
  images, the prune declined (ruling #137). Load was 4.66 and falling, 27,681 MB available, the containers healthy, no
  OOM, the co-tenants green (`/opt/meddoc-pro/docs/preflight-reports/preflight-20261221T121135Z.md`, untracked by design).
- **12:11:40Z, QUIET-HOLD set** (transcript lines 5438-5439).
- **12:11:40Z-12:14:05Z, the inert pass** (`lead/inert_r48.sh --apply`): 57 package script names, 118,507 copies,
  118,183 readable ones made mode 000, and **0 readable copies left** (`lead/inert-apply-20261221T121140Z.console`).
- **12:32:35Z**, the merge commit's runs read complete (above).
- **12:32:41Z, BASELINE PASS** (`baseline_diff_r48.sh`, verdict written 12:32:43Z): 412 rows exact; 40 coding rows as
  members' finished coding moves them. `dictation.sweep` grew 39,509 -> 39,616 (a count that may only grow), and
  `r43_bulk_rate` stayed 0 -> 0.
- **12:34:24Z, BASELINE PASS again**, before cms-facts (verdict 12:34:26Z): the same, with `dictation.sweep` at 39,620.

Every phase ran through `act_r48.sh` and the door, each ending exit 0:

| phase | from - to (UTC) | receipt | what it read or did |
|---|---|---|---|
| preflight | 12:32:51-12:33:02 | `preflight-20261221T123259012939Z.json` | "baseline recorded; no blocking problem"; release 4.7's pair serving on 9150 |
| image | 12:33:17-12:33:53 | `image-20261221T123350152538Z.json` | `cpt-studio:2bd81d4e443f` = `sha256:1dd4928a495b`; every layer before the source copy cached, the pip layer among them (the build log); the converter self-test "ok, a PDF of 10121 bytes" |
| converter | 12:34:01-12:34:17 | `converter-20261221T123412276221Z.json` | release 4.7's converter (`fb8d3a07e267`) replaced; `1dd4928a495b` running with no network |
| cms-facts | 12:34:33-12:35:20 | `cms-facts-20261221T123515448764Z.json` | the nine pinned files in their order: release 4.1's eight "already loaded", not copied; CMS's anesthesia base units 2022 "loaded", copied (276 rows); CMS_FACTS checker |
| preflight (TAG before-app) | 12:35:32-12:35:43 | `preflight-20261221T123537921053Z.json` | read again within 900 s of the pre-app reading |
| pre-app (`pre_app_r48.sh`) | from 12:35:47 | `act/pre-app-r48-2bd81d4e443f-before-app.log` | PRE-APP PASS: 54 migrations applied, 54 on disk, pending none; the reading equal to the Baseline but its three declared rows; release 4.7's pair on 9150 with the declared figures |
| app | 12:36:02-12:38:59 | `app-20261221T123854376594Z.json` | blue/green 9150 -> 9151; 302 of 302 samples 200; the drain of 9150 130.5 s, 0 connections; billing off; coding live, effort high; 8 documents at once, 25 US dollars; Dictation live in both modes; the seven feature settings, `CPT_STUDIO_QUOTE_CHECK=on` among them; the stored states recomputed: 151 encounters, 89 kept, 0 changed |
| verify | 12:39:18-12:39:29 | `verify-20261221T123925074030Z.json` | "installed 2bd81d4e443f verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy: 2 finding(s) (D27)" |
| provision-anesthesia | 12:39:39-12:39:50 | `provision-20261221T123947328837Z.json` | "accounts owner-anesthesia created, review-agent-anesthesia created"; require_password_change true; reset_passwords false; specialty anesthesia |

The app's steps were:

- S1 12:36:18.130Z;
- S2 12:36:21.651Z;
- S3 12:36:23.775Z, with the switch applied at 12:36:24.803Z (the vhost `5939fd71...` -> `994705fe...`, STAGE_9150 ->
  STAGE_9151; HTTPS 200);
- S4 12:36:27.675Z;
- S5 12:36:37.330Z;
- S6 12:38:48.717Z.

The availability record ran 12:36:18.130Z-12:38:48.707Z and saw both releases' digests (`1f1a23a0c455ad4f`, then
`14347d5b5295af1a`). The migrate ran once: "No migrations to apply." The install counts read 240 encounters, 151 coded
and 0 unknown outcomes. The receipt's check of unrunnable stages read 0 stuck and no unknown kind (known: `code`,
`date`), and it lists the anesthesia mode `anesthesia@1`.

The app's one item for the owner is the standing one releases 4.6 and 4.7 printed too: "the tables of the Fable coding
build already hold rows". It is no finding. The verify's two TLS policy findings are the standing D27 item: TLSv1.3
ChaCha20 accepted on cpt.quillmd.com and admin.quillmd.com, the same as releases 4.6's and 4.7's verify.

**The provisioning** ran after verify, under the declaration app ran under, while `/health/` answered ok with the
revision's digest `14347d5b5295af1a`. The read-only count came first: "0 studio_user rows named owner-anesthesia or
review-agent-anesthesia". The installer was given `--by` the person running the act. The receipt and the phase's act
log carry that name; it is not repeated here. The installer's own log of the one-shot
(`provision-20261221T123939611151Z-01-provision.log`) reads: owner-anesthesia created (owner), review-agent-anesthesia
created (reviewer), and the workspace `d5b0242e-83cc-44dd-b2c7-d7c3f10996aa` (Anesthesia, anesthesia) created. The
receipt names the accounts' two files by path. Neither file was opened, and the receipt's lines naming them were not read
for this report.

## Each declared row against what was read

**Before app**, `pre_app_r48.sh` started at 12:35:47Z. Its reading was read at 12:35:50Z
(`act/baseline-r48-pre-app-20261221T123547Z.txt`, sha256 `0ca199f8130cc773`). Against the declared Baseline it found
410 rows exactly, 40 coding rows as a member's finished coding moves them, and the three rows cms-facts declares, each at
its declared value:

| row | declared | read |
|---|---|---|
| reference_sources | 9 -> 10 | 9 -> 10 |
| reference_facts | 81516 -> 81792 | 81516 -> 81792 |
| reference_source cms-anesthesia-base-units-2022 cms-anesthesia-base-units 2022 276 | from nothing -> `40a09bcd128dd18569a0a01e4fc4cffe` | from nothing -> `40a09bcd128dd18569a0a01e4fc4cffe` |

`dictation.sweep` grew 39,509 -> 39,622 and `r43_bulk_rate` stayed 0. Nothing of the anesthesia category was there
before app: both accounts' `r48_password_set` read absent. The gates also held:

- no job active, and no run reserved, sending or unknown;
- no round in a state outside the revision's ten;
- release 4.7's pair on 127.0.0.1:9150, with 8 documents at once, 25 US dollars and the worker's 2560m cap;
- quillmd-cpt the declared STAGE_9150;
- the database container the declared one (`1c5498b3aacc`, started 2026-12-18T06:58:43Z).

It ended `PRE-APP PASS`. The lead's copy, `lead/pre-app-window.console`, is the log byte for byte.

**The post-check** ran at 12:46:30Z, S4 + 10 min 2 s (`ACT_STARTED` 2026-12-21T12:33:17Z, the image log's start). It
ended **`post-check exit 0`** (`act/post-check-r48-20261221T124630Z.log`, sha256 `14af2a90164ff70f`; the lead's copy,
`lead/post-check-window.console`, is the log byte for byte). Its before is the reading app ran on (12:35:50Z). Its after
was read at 12:46:31Z (`act/baseline-r48-after-20261221T124631Z.txt`, `5955b60b5ca18b3f`). Its expected deltas are the
act checkout's EXPECTED.txt:

| row | declared | read |
|---|---|---|
| categories | 6 -> 7 | 6 -> 7 |
| workspaces | 9 -> 10 | 9 -> 10 |
| users | 21 -> 23 | 21 -> 23 |
| table_rows studio_user | 21 -> 23 | 21 -> 23 |
| memberships | 19 -> 21 | 19 -> 21 |
| audit_event account.provisioned | 13 -> 15 | 13 -> 15 |
| category anesthesia fable-coding@1 | from nothing -> present | present |
| workspace anesthesia Anesthesia | from nothing -> present | present |
| member owner-anesthesia anesthesia Anesthesia owner | from nothing -> t | t |
| member review-agent-anesthesia anesthesia Anesthesia reviewer | from nothing -> t | t |
| account owner-anesthesia human t owner | from nothing -> t | t |
| account review-agent-anesthesia agent t reviewer | from nothing -> t | t |
| r42_access anesthesia | from nothing -> none | none |
| r48_password_set owner-anesthesia | absent -> usable | usable |
| r48_password_set review-agent-anesthesia | absent -> usable | usable |
| r48_password_change owner-anesthesia | absent -> t | t |
| r48_password_change review-agent-anesthesia | absent -> f | f |

`audit_events` moved 3,211 -> 3,213 by its declared parts. **Unexpected differences: 0.** Also read:

- **the database:**
  - 0032 is still the last migration applied, the seven dictation migrations are applied, and every index is valid;
  - the database container is as declared (`1c5498b3aacc`, no restart);
  - every other account's password hash is unchanged (`r48_password_others`), so no member's password changed in the
    window;
  - every workspace's switch row and category are as the reading app ran on holds them, and there is one workspace
    more, the anesthesia category's, its switch row none;
- **health:** status ok and database ok, serving the revision (digest `14347d5b5295af1a`);
- **the co-tenants:** green;
- **the ingress:** quillmd-cpt is the revision's stage for 9151 (`994705fe8e61`), and the certificates are as before;
- **images:** release 4.7's `fb8d3a07e267` is kept with its revision `09dee0ef3f3b` (the switch-back's way back);
- **the web and the worker:**
  - the web started at S1 and the worker at S4, with no restart and no kill for memory;
  - the web runs one gunicorn master and four workers;
  - both hold the declared seven feature settings and the coding figures 8 and 25;
  - the worker runs under the declared cap (`memory=2684354560 memory_swap=2684354560`);
  - Dictation's settings and modes are release 4.7's, and the speech key is bound into the worker alone;
- **billing:** off, with no payment key and no billing row;
- **use:** no document made since the reading app ran on (`post-check-made-since-20261221T124633Z.txt`:
  `encounters_made_since 0`), and the record equation holds since S4;
- **the phases:** in order. The provisioning came after verify, with its two accounts created, and there was no access
  act and no secrets, cert or https-vhost phase.

Two lines of the post-check log were not read for this report. Every read for it went through a secrets filter that
drops any line holding the letters c, r, e and d in a row, and these two hold them. D1235 point 3 records that the
anesthesia agent's file is present, 0600, by path.

**Compared again for this report**, row by row, the two readings differ in the seventeen declared rows and otherwise only
in rows the comparison sets aside:

- read_at, and the newest audit row (now account.provisioned at 12:39:46Z);
- the connection ages;
- the password digests that the new accounts move (judged by `r48_password_others`, which is unchanged);
- `studio_securityevent` and `dictation.sweep`, +21 each (the dictation loop's sweeps);
- the new workspace's two release 4.6 rows by its id (`r46_access` none, `r46_workspace` anesthesia).

The `r42_access` rows of three categories with two workspaces each come in a different order, with the same two values.

## The live check: run as packaged, 76 of 76

The live check (`live_check_r48.py --mode live`, 12:46:51-12:46:54Z, the newest passing post-check log given) ended
**76 of 76 checks passed** (`lead/live-check-window.console`, sha256 `ba48eb9187b6a131`;
`act/live-check-20261221T124651Z/summary.json`, `c0f3903227489399`). It opened no document and sent no AI request.
Release 4.8's rows:

- the revision's client header (`customer-2026-12-19`) answered 200, and release 4.7's (`customer-2026-12-18`) 409
  `client_outdated`, so a page of release 4.7 left open is told to reload;
- the page shell names this tree's `app.e30ab05107cb.js` (moved), `billing.27bb41769d71.js`, `bulk.c1a2cd1d86f9.js`,
  `bulk.1d0a0cce8f8f.css` and `styles.f1352056d7d6.css`. Each hashed file answered 200 and immutable. `dictation.js`
  and `dictation.css` are hashed as this tree hashes them (the declaration's `2b4f351fcbc5`, moved, and `44daf502d3e1`);
- the served app.js (319,997 bytes) carries the anesthesia surfaces' words: MINUTES_NOT_GIVEN and the base units line's
  opening ("CMS base units (Medicare): "), each cut from the tree's own app.js;
- release 4.7's and release 4.6's rows are carried: the quote check's words, the plain page words, the upload name rule,
  the accept list and the "Upload many" link;
- also passing: both hosts' /health/ with the revision's digest, billing's 404s with billing off, the member's 404 on
  /ops/, Dictation's routes answering as unknown paths, `/api/bulk` as the agent (equal in both reads), the GI agent's
  sign-in and sign-out (the ended session replayed 401), and the admin rows (the AMA line and the hashed fonts).

**No live walk was planned or run.** An anesthesia line's details appear only on a coded anesthesia record, so no check
could upload a document that proves them without a paid coding round in a practice. Their paid end-to-end runs are
anesthesia's paid pairs on their test copies, never a real doctor's visit. The anesthesia practice's existence is the
post-check's to show, and no account the lead can sign in with belongs to it.

**The install finished:** QUIET-HOLD was removed at 12:47:06Z (transcript line 5732). The owner was told in one message,
the last of its turn, at 12:49:52Z (transcript line 5903; see The told messages). It said:

- release 4.8 is installed and every check passed (0 unexpected changes, 76 of 76 live checks);
- CPT Studio is his and every member's to use again, so the stay-off is over;
- an open page asks once to reload;
- the first hour's error reading runs at about 13:36 UTC.

One more line of it (238 characters) is one the secrets filter drops, so it was not read for this report. The runbook's
step 12 puts the anesthesia owner's first sign-in within 72 hours in this message.

Between the QUIET-HOLD's removal and that message, the lead relaunched the stopped lanes (12:47:42Z-12:49:20Z,
transcript lines 5751-5859; preflight `preflight-20261221T124849Z.md`, load 0.86, no cptg-* container), so that the
message could end the turn. None of them touches live.

## The access report (S3 + 1 h)

`REV=2bd81d4e... DECL=docs/foundation/mutations/20261221-cpt-studio-release-4-8-install.md access_report_r48.sh act`
ran from 13:37:06Z and printed exit 0 at 13:37:08Z (transcript lines 6129-6130; `lead/access-report-act.console`, 49
lines, sha256 `f213f62d12a0d14c`). It read both access log files whole (`cpt-studio-access.log` and `.1`), and no line
lacked a time. The windows come from app's own receipt:

- **the hour before S1** (11:36:18Z-12:36:18Z, inside the stay-off): cpt 4 requests (HEAD / 2, GET / 1, GET /login/
  1), admin 17, 5xx 0. This is context only, never judged;
- **the new web's first hour from S3** (12:36:23Z-13:36:23Z): cpt 344 requests (2xx 319, 3xx 2, 4xx 23, 5xx 0) and
  admin 165 (2xx 18, 3xx 21, 4xx 126, 5xx 0); 429 0 and 503 0; the document view answered 0 times. The /health/
  requests (313 in the hour, 5xx 0) are set aside, as the availability record judges them.
  - Besides /health/, cpt had 40 requests in the hour. All of them fall on routes the live check reads, its refusals
    among them. Nothing in the hour's counts shows a member's use.
  - The admin host's 126 4xx sit mostly on 121 GET requests to paths outside the report's templates ("GET other"). The
    access report does not judge 4xx and does not name their source, and this report does not guess it. For
    comparison, release 4.7's first hour had 5 admin 4xx.

**The verdict: no 5xx from the new web in its first hour to any request but /health/, and no /health/ 5xx after the
availability record's end.** There was nothing to judge, so no STOP AND JUDGE. The ruled act is complete (D1236).

## Measured times

- The act's changing phases ran from the image's start, 12:33:17Z, to the provisioning's end, 12:39:50Z: 6 min 33 s
  (5 min 42 s to app's end). App alone took 2 min 57 s, of which the drain of 9150 was 130.5 s.
- The told "about 3 minutes" is the rehearsal's ACT_MINUTES 3 (128 s). By RESULT.md's own "Not measured" list, it does
  not count the drain, live's reads or the provisioning.
- cms-facts took 47 s on live, against the rehearsal's 59.6 s.
- From the declaration's merge (12:09:19Z) to the install-finished line (12:49:52Z): 40 min 33 s. Of these, 23 min 5 s
  were the wait for the merge commit's CI (to 12:32:24Z).
- The stay-off ran from 10:30Z to the install-finished line at 12:49:52Z: 2 h 19 min 52 s.
- main's cpt-studio citation on the revision took from 07:08:20Z to 11:36:45Z: attempt 1 ended at 08:56:10Z, and attempt
  2 ran from 09:52:44Z for 1 h 44 min.

## The cost

- **At install: nothing new.** The act made no AI call: `provider_runs` stayed 663 (`provider_runs_sent` 627) from the
  reading app ran on to the after reading, and no document was made. The provisioning sends nothing. The live check
  sends none: it uses GET and HEAD, plus the GI agent's own sign-in and sign-out.
- **The paid tests that carried the release** (PAID_CHECKS_RESULT; PAID-CHECKS.md filled in place by D1225, sha256
  `77a720f0503b4be8`; each figure from its decision):
  - pair A, $3.723248, at `b3625ffa` (D1059);
  - pair B, $4.145224, at `23da08ee9bd8` (D1113);
  - pair D, $4.255216, at `041cedacb` (D1131);
  - pairs C, E, F and G, $16.824448, at `77317aa56e` (D1176; C alone $2.038560, D1174). G failed on c13h's
    labor-epidural time and was repaired by S8 (D1180);
  - the re-test of G and E at the merged head `5ac78f95`, $10.288632 of its $14 cap (G again $5.256904, E again
    $5.031728; D1200, D1225);
  - in all, $39.236768: the "about $39" the owner was told. The model words carry no paid test (D1168).
- **After install**, on the funded account with billing off, the costs are the declaration's:
  - an anesthesia document takes two coding rounds, and each anesthesia request is about 40% longer;
  - that comes to about $1.86 to $2.57 a document on the paid test copies;
  - the model words send nothing;
  - every other practice's requests are release 4.7's.

## Deviations and findings

- **main's cpt-studio run on the revision failed one test on a flake older than 4.8** (attempt 1, 07:08:20Z-08:56:10Z).
  - The test's assertion found '2026' inside the round's random UUID (`...d6202668`), not in a date.
  - `tests/test_bulk_flow.py` is unchanged since `bdb0102e` (2026-12-11), and the same test passed at `a9e443e8` and in
    the final suite.
  - It was re-run on the same SHA as attempt 2 (09:52:44Z, nothing in flight on main), which passed at 11:36:45Z.
  - Fixing it before the act would have moved main and voided the revision's package, rehearsal and citation, so its
    repair is its own PR after the act (D1232).

  The act still began well inside the window (12:32:51Z). No gate was shortened.
- **One package mutant could not apply.** D-PAIDFILL's anchor is the PAID-CHECKS.md placeholder that D1225 filled in
  place, so it occurs 0 times, and an unapplied mutant proves nothing. The lead re-aimed it by hand at the filled cell
  (`lead-1b027919/mut_paidfill.py`, sha256 `77b127c83b640db2`, the batch's own method):
  - the control passed 71 of 71;
  - it printed "mutation applied: True";
  - `t_docs_r48.py` exited 1 with one red check, its own;
  - it printed "restored: True" (sha256 `77a720f0503b4be8`, the package's).

  So 158 of 158 were killed (D1230 point 2; transcript line 3200). The package's mutant list was not edited, and the
  stale anchor is recorded for the next re-run.
- **The fill's verifier passed 32 of 33 filled values.** The 33rd, MAINTENANCE_TIMES, was marked wrong only because its
  quoted command output shortened a path to its basename. The lead made five repairs by counted edits before item 8:
  - the runner guard;
  - MAIN_DIFF 1's time;
  - the full path quoted;
  - BROWSER_GATE's counts asserted;
  - both CI attempts stated.

  `fill_r48.py` went `50094905` -> `ea2c1e4c` and `item8_r48.sh` went `5388c314` -> `217d89f5` (D1232 point 4; each
  hashed again for this report).
- **The quiet window stopped the other lanes rather than waiting for them** (D1234 point 5). The section reader's full
  suite was stopped in its browser phase and run again from the start after the act (12:48:52Z, D1236 point 3). **One
  waiting script of the cost lane survived the stop** (D1237 point 1). It ran no test.
- **The lanes were relaunched before the install-finished line**, between the QUIET-HOLD's removal (12:47:06Z) and the
  line (12:49:52Z), so that the line could be the last message of its turn. None touches live, and the access report
  reads live's nginx log alone.
- **Two records were kept in the transcript, not in files.** Release 4.7 kept its merge commit's citation
  (`ci/ci-citation-26a016b0.txt`) and its install-finished line (`told-finished.md`) as files. For release 4.8:
  - the merge commit's runs are at transcript line 5503 and in D1235 point 1;
  - the install-finished line is at transcript line 5903, and `pending/told-r48/` holds `told-1.md` alone.
- **The lead's record ran ahead of one event and misdated it** (D1237 points 2 and 3):
  - D1235, written at 12:47:26Z, records the owner told 2 min 26 s before the line was sent;
  - D1236 gives that line's time as about 12:52Z, where its record says 12:49:52Z.
- **Findings:** three, each recorded as a correction in DECISIONS D1237 (the waiting chain-2.sh; the record written ahead of the install-finished line; that line's time guessed). None changes a verdict of the act.

## Known limits (from the declaration; unchanged)

The declaration's Known limits and What is not claimed stand as written. In short:

- the anesthesia category's own (D1174, D1176, D1180):
  - L3-A2: the earlier web's approvals of held anesthesia lines after a switch-back;
  - L3-A3: an undone same-revision app re-run whose parked-image read fails closes anesthesia practices for good;
  - L1-CLIN-2: two codes under one anesthetic, where both reads must agree;
  - L1-CLIN-3: a second check's single disputed anesthesia field is stored on no row;
  - L4-3: an absent correct_anesthesia is read leniently;
  - answers are matched to questions by their whole recorded text;
  - no time units and no payer rule; base units on a Medicare claim alone; two rounds a document;
- the model words' own (D1171): the recorded LOW findings of its refutation, not repaired;
- a switch-back that stops after its close leaves release 4.8 serving and the anesthesia practice closed for good
  (B-SB-UNDONE);
- the provisioning step and ruling R1's switch-back close are held by the anesthesia branch's tests, not rehearsed (D1204
  (2)). ACT_MINUTES holds no provisioning term;
- the accounts' names are this package's, on the pattern of releases 4.1 and 4.6;
- the paid figures come from the anesthesia copies' made-up records. No real doctor's document was paid-checked, and no
  certified anesthesia coder has checked the keys (a blind Fable coder did, D1173);
- release 4.7's own limits;
- not claimed: that anesthesia coding is right on a real anesthesia record (the first real one is a member's); that no
  customer can ever read a vendor's name; that the live check exercises an anesthesia round.

## The switch-back pair

Release 4.7's pair is `09dee0ef3f3b` with image `sha256:fb8d3a07e267...`, kept and verified by the post-check. The way
back is `act_r48.sh switch-back`:

- `switchback_read_r48.sh` first, listing by id the anesthesia rounds, the practices and their members, and the base
  units source;
- then a SWITCH_BACK_DECISION_FILE;
- release 4.7's pair with `--provider-mode disabled --coding-mode live --authorization-ref
  docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --billing off`;
- the switch from STAGE_9151 back to STAGE_9150;
- nothing of the database undone (no migration).

Its limits are as told:

- Dictation Studio shows but sends nothing.
- The anesthesia practice closes for good. Its resumable rounds fail; there is no upload, coding or specialty change
  there; its documents stay readable and its accounts can still sign in. A forward install does not reopen it, and a new
  practice needs a new declaration and new accounts.
- An anesthesia round already done shows as plain rows on release 4.7, whose web must not be used to approve a held
  anesthesia line.
- CMS's base units stay in the store, read by no release 4.7 code.
- The model words revert on release 4.7's surfaces.
- An open page reloads once.

Not run.

## The owner items still open

- **The anesthesia owner's first sign-in** (this act's, and his alone, as told): `owner-anesthesia` chooses its password
  at the first sign-in, by 2026-12-24T12:39:39Z. That is 72 hours from the provisioning phase's start, as release 4.6's
  report counted them. After that, an operator's reset on the console gives a new password and a new 72 hours.
- **The eyes owner's first sign-in** (release 4.6's): this act's Baseline (11:38:58Z) reads `owner-eyes`'s change flag
  as `f`, where release 4.7's item 8 read `t`. The Baseline's newest audit row is a `member.password_changed` at
  2026-12-20T16:50:00Z. The item reads done.
- Not this act's: the paid tests ahead in the other lanes come to about $86.5 against the $80 a test may reach, and the
  owner decides (class d) before the last of them (D1233 point 6).

## What is left

From D1235 point 6 and D1236 point 4:

- **this report**, through a PR and `scripts/merge-pr.sh`;
- **close-out**, each by the sanctioned path:
  - the dry checkout `/opt/meddoc-pro/.worktrees/cpt-r48-act-20261221-dry` and the act checkout. Release 4.7's
    close-out kept its own act checkout for a switch-back and removed the one before it;
  - `docs/cpt-r48-declaration-20261221` retired (`scripts/retire-branch.sh`);
  - the local anesthesia branch `feat/cpt-anesthesia-20261217` and its worktree
    `/opt/meddoc-pro/.worktrees/cpt-anesthesia-20261217` (its remote already deleted, D1230 point 5);
  - the rehearsal's `cpt-r48-test:*` images and its root-owned synthetic keys (the documented root-via-docker path);
  - the release's scratch and the inert copies, the verifier's `lead/fill/verify` copies, and the before-told and item-8
    readings;
- **the flaky test's repair**, in its own PR: `tests/test_bulk_flow.py`'s year check is to read the structured fields,
  or to strip the hex ids before its substring check (D1232 point 1).

## The receipts, logs and consoles of record, by path and sha256 (first 16)

Receipts and one-shot logs under `/home/claude/cpt-studio-install-20261023/`:

- `preflight-20261221T123259012939Z.json` `d408fef4a10a67b3`
- `image-20261221T123350152538Z.json` `a296e93b2d057c19`
- `image-20261221T123317957643Z-01-docker-build.log` `3c9965e35eecf467`
- `converter-20261221T123412276221Z.json` `74bb61f6c2a35e62`
- `cms-facts-20261221T123515448764Z.json` `7689f63b308ec3cb`
- `cms-facts-20261221T123433986676Z-09-import-cms-anesthesia-base-units-2022.log` `bf4fa3ce4676cad3`
- `preflight-20261221T123537921053Z.json` `88f665ede46a6a82`
- `app-20261221T123854376594Z.json` `4dfcf5d148dcbb2a`
- `app-20261221T123603317090Z-01-migrate.log` `3b2acf488803be14`
- `app-20261221T123603317090Z-02-nginx-t.log` `e72b5d57ee308d2a`
- `verify-20261221T123925074030Z.json` `64ad6fe6d3b8bc69`
- `provision-20261221T123947328837Z.json` `04024938e1336e7c`
- `provision-20261221T123939611151Z-01-provision.log` `7e022574373611a2`

The act's logs under `/home/claude/cpt-r48-act-20261220/release/act/`:

- `act-r48-preflight.log` `b937675f78d4f4c6`
- `act-r48-image.log` `32c5b91185c631d6`
- `act-r48-converter.log` `e5167b8af21e5994`
- `act-r48-cms-facts.log` `a7330a7b660126fc`
- `act-r48-preflight-before-app.log` `d92fba0b179ceca0`
- `pre-app-r48-2bd81d4e443f-before-app.log` `6c8114edcae349fe`
- `act-r48-app.log` `3b2c9981ab6a4f4c`
- `act-r48-verify.log` `8797260789114eb0`
- `act-r48-provision-anesthesia.log` `5afd6a864de9def5`
- `post-check-r48-20261221T124630Z.log` `14af2a90164ff70f`
- `post-check-app-facts-20261221T124630Z.json` `7f773b8d4a876c34`
- `post-check-made-since-20261221T124633Z.txt` `bc15fa13d53dbdcc`
- `live-check-20261221T124651Z/summary.json` `c0f3903227489399`
- `baseline-r48-before-preflight-20261221T123240Z.txt` `bb2ce61343cbddba`
- `baseline-r48-before-preflight-20261221T123423Z.txt` `0821d8ba415c7d13`
- `baseline-r48-pre-app-20261221T123547Z.txt` `0ca199f8130cc773`
- `baseline-r48-after-20261221T124631Z.txt` `5955b60b5ca18b3f`
- `held-check-20261221T095412Z.txt` `eea37ed24ae4a2a9`
- `main-diff-r48-20261221T084205Z.console` `938615b8104e8c54` (CANDIDATE_TREE)
- `main-diff-r48-20261221T113901Z.console` `cabd2292c026c4c6` (reading 1)
- `main-diff-r48-20261221T120901Z.console` `28f8477f198d9a71` (reading 2)
- `main-diff-r48-20261221T120930Z.console` `16a5736144ecc8b4` (reading 3)
- `pre-app-r48-2bd81d4e443f-item8-dry-113856.log` `4766f401f78433dd` (item 8's dry pre-app)

The lead's consoles and readings under `/home/claude/cpt-r48-act-20261220/lead/`:

- `phase-preflight.console` `12ba4ced4be8529f`
- `phase-image.console` `3af7de94e5a1e803`
- `phase-converter.console` `824bf6a6969cda7a`
- `phase-cms-facts.console` `e440539d2f3faf6a`
- `phase-preflight-before-app.console` `cbd22fc408738086`
- `pre-app-window.console` `6c8114edcae349fe`
- `phase-app.console` `3ea35c2be4e92ac8`
- `phase-verify.console` `6f0f5c665deefa69`
- `phase-provision-anesthesia.console` `d1a0ca71e22dc79c`
- `post-check-window.console` `14af2a90164ff70f`
- `live-check-window.console` `ba48eb9187b6a131`
- `baseline-diff-1.console` `2f52293130a2cdd8`
- `baseline-diff-2.console` `5aeb5a946de2c43a`
- `inert-apply-20261221T121140Z.console` `ba9ed09616becf85`
- `item8-run-20261221T113855Z.console` `4124740fc77d4a28`
- `access-report-act.console` `f213f62d12a0d14c`
- `ci-2bd81d4e.txt` `58c8e3441585836c`
- `ci/run-50748648267-failed.log` `f8a2c6fbfcac7844`
- `WINDOW-r48.md` `59613006b231f2ef`
- `receipt-preflight.txt` `3209833f0400bfe9`
- `receipt-app.txt` `a075423d82709a51`
- `before-told/baseline-r48-before-told-20261221T085009Z.txt` `649e76d314f3be4b`
- `fill/item8/20261221T113856Z/baseline-r48-item8-20261221T113856Z.txt` `08947732f16bbb78` (the Baseline)
- `fill/item8/20261221T113856Z/DECLARATION-filled-20261221T113856Z.md` `3d7ea76fd0d8212a`
- `fill/item8/20261221T113856Z/FILL-LOG.md` `32710d6e82456d69`

The act checkout, `/opt/meddoc-pro/.worktrees/cpt-r48-act-20261221/`:

- `docs/foundation/mutations/20261221-cpt-studio-release-4-8-install.md` `3d7ea76fd0d8212a`
- `DECLARED_BASELINE.txt` `08947732f16bbb78`
- `BEFORE_APP_DELTAS.txt` `7eacb33f44d77354`
- `EXPECTED.txt` `ed9d136771267cdb`

The package, the rehearsal and the preflight reports:

- `/home/claude/cpt-r48-act-20261220/release/RUNBOOK-r48.md` `8aaceb545c593b0f`
- `/home/claude/cpt-r48-act-20261220/release/REPOINT-RECORD-20261221T071019Z.md` `73f8c19e572d23d5`
- `/home/claude/cpt-r48-act-20261220/release/release_r48.json` `3054cbe4bc424818`
- `/home/claude/cpt-r48-act-20261220/release/PAID-CHECKS.md` `77a720f0503b4be8`
- `/home/claude/cpt-r48-act-20261220/release/scratch/test-work-20261221T071027Z/summary.txt` `5528b343f8f63882`
- `/home/claude/cpt-r48-act-20261220/release/scratch/mutants-20261221T072713Z/summary.txt` `8c8dc4f48668c733`
- `/home/claude/cpt-r48-act-20261220/lead-1b027919/run_tests-2bd81d4e.log` `6ce07bf4eecc26f4`
- `/home/claude/cpt-r48-act-20261220/lead-1b027919/run_mutants-2bd81d4e.log` `4483528212e6ff04`
- `/home/claude/cpt-r48-act-20261220/lead-1b027919/mut_paidfill.py` `77b127c83b640db2`
- `/home/claude/cpt-r48-act-20261220/rehearsal-1/RESULT.md` `a6c96e5f94a8fa39`
- `/home/claude/cpt-r48-act-20261220/rehearsal-1/logs/rehearsal.log` `36f78c81feb960de`
- `/home/claude/cpt-r48-act-20261220/rehearsal-1/harness/logs/rh.log` `f7902f8a3073abd9`
- `/opt/meddoc-pro/docs/preflight-reports/preflight-20261221T121135Z.md` `6299e5877e2a38f9` (untracked by design)
- `/opt/meddoc-pro/docs/preflight-reports/preflight-20261221T124849Z.md` `d8d831cbd645b862` (untracked by design)

## The told messages

They are in session `1b027919-0173-4160-89b9-92b71cc42777`'s transcript
(`/home/claude/.claude/projects/-opt-meddoc-pro/1b027919-0173-4160-89b9-92b71cc42777.jsonl`), read as JSON:

| message | line | time (UTC) | stop reason | length | sha256 |
|---|---|---|---|---|---|
| told (item 5) | 3569 | 2026-12-21T08:51:52.378Z | end_turn | 2,410 characters (2,410 bytes) | `50703f279fe47a1e5a9f9db25bfd8286c677d731a106538647bbff9fad0467d3` |
| install finished (item 12) | 5903 | 2026-12-21T12:49:52.028Z | end_turn | 527 characters (527 bytes) | `5f22e49b3dd1114403367f5ef323a2135096370e288741f6e9cc885718febd2d` |

- Each is one text block, and each ended its turn:
  - after line 3569, the next assistant record is line 3890, which follows the user record at line 3876 (a task
    notification, 09:51:27Z);
  - after line 5903, the next assistant record is line 6127, which follows the user record at line 6122 (13:37:00Z).
- The told text is kept at `/home/claude/cpt-lead-20261221/pending/told-r48/told-1.md` (0600): the sent text plus one
  final newline, 2,411 bytes, sha256 `68d14feb6f5f7ed2`. Less that newline, it is the record's text byte for byte
  (2,410 bytes, `50703f279fe47a1e`), as the declaration's OWNER_TOLD states.
- The install-finished text is not kept as a file; its record is the record.
- The owner's typed messages in the session are two, at lines 12 (05:21:03Z) and 693 (05:35:46Z), both before the told
  message.

The lead's record is DECISIONS.md D1228-D1236
(`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`). Three of its lines are ones the secrets
filter drops: one of D1228, D1235 point 4 and D1236 point 1. They were not read from the file for this report. D1236
point 1's opening words were read from the lead's write of it (transcript line 6161), through the same filter.
