# CPT Studio release 4.4 (acd18b7a8eba to c17aba6df8f6): Dictation's table sections and Auto mode installed live on 2026-12-15 - one window, the post-check, the live check and the first hour

**Outcome.** Release 4.4 was installed in one window on 2026-12-15. It brings:

- Dictation's Auto mode: the note type is read from the doctor's own words, or he picks it at "Choose the note type";
- table sections for the vein duplex note, with a note-blind checker read and a referee for the cells the two readings
  disagree on;
- Django 5.2.20.

It went through the ruled-act door, each phase's receipt read before the next. The blue/green switch ran from 9151 to
9150 at 02:02:42Z: 302 availability samples were taken during it, and none was other than 200. Every check after the
install passed:

- verify;
- the post-check, every section exit 0: the four declared rows moved exactly as declared, with 0 unexpected
  differences;
- the live check, 69 of 69;
- the first hour's access report, with no 5xx outside /health/.

One migration ran, as declared: dictation `0007_choose_mode`, which adds the column `dictation_dictation.choose_mode`
(NOT NULL, database default `'doctor'`). Billing stayed off, Dictation stayed on with both modes live, and the clinical
counts did not move. The install cost nothing.

**Three things did not go as planned**, set out in "The live walk, and the evidence for Auto's type read" below:

- the live walk on the made-up smoke doctor did not run, because no account the lead can sign in with on live may
  dictate;
- Auto's note-type read has never been sent to the AI provider, although the package said it had;
- so no paid run of the released code exists. The table notes' paid evidence was measured at an earlier head and
  carried to the revision by judgment.

## The revision, the declaration and the citations

- **The revision** is `c17aba6df8f6cb000905fe653a52712f26155627`, the merge of PR #1570
  (`feat/dictation-tables-auto-20261208`) at 2026-12-14T19:53:10Z. It was cited on `main` by full sha and by branch,
  both views agreeing (read at 2026-12-14T21:35:19Z). Each of these runs ended `success`:
  - CI `49378016243`
  - cpt-studio `49378016121`
  - secrets-scan `49378017195`
- **The rehearsal of record** passed at 2026-12-14T20:42:31Z: REHEARSAL PASS, 56 of 56 gates, and every load sample
  200 (`/home/claude/cpt-r44-20261214/rehearsal-1/RESULT.md`).
- **The package's tests** at the revision: 20 of 20 test files exited 0, and 1,450 of 1,450 checks passed
  (`/home/claude/cpt-r44-20261214/lead/verify-run_tests-final-232651.log`). Its mutation batch: controls 19 of 19,
  mutants 99 of 99 (D928).
- **The declaration** is `docs/foundation/mutations/20261215-cpt-studio-release-4-4-install.md` (sha256
  `b0d5e39dae3cd8b6...`).
  - It was committed as `04a1521dce07` at 2026-12-15T01:04:16Z, 56 minutes before the window opened. Its Baseline was
    read at 01:00:27Z, after the stay-off began at 01:00Z.
  - It reached `main` through PR #1575, whose merge commit is D = `01276f603f47389322a3a09c341ed4f882afead6`
    (01:31:33Z). Its body is byte-identical to item 8's final text (sha256 `b0d5e39d...` both).
  - PR #1575's runs: CI `49434970812` success, secrets-scan `49434970809` success.
  - D's runs, read by full sha and by branch: CI `49439002561` success (01:54:02Z), secrets-scan `49439002438`
    success.
- **D against the revision.** D differs from the revision in one file, the declaration. Nothing under
  `cpt-studio/`, the door or the co-tenant check moved: `main_diff_r44.sh` read EQUAL three times (01:01:46Z;
  01:31:18Z, immediately before the merge; 01:31:47Z, against D).

## The window (2026-12-15, opened 02:00:00Z)

The owner was told in four messages between 22:55Z and 00:27Z:

- the first (22:55Z) gave a stay-off from 02:00Z and a 04:00Z-05:30Z window;
- the second (23:33Z), after his reply, moved them earlier: the stay-off from 01:00Z and the 02:00Z-03:30Z window;
- the third and fourth (00:26Z, 00:27Z) repeated those times and added switch-back limits the first two had lacked.

No audited action had been taken on live since 2026-12-06: the last audit row was an `export.created` at
2026-12-06T01:45:23Z. The sign-in count stood at 226 at every reading, from 2026-12-14T22:54:48Z through the
post-check.

Before the first phase:

- The preflight report was `docs/preflight-reports/preflight-20261215T015818Z.md`: report-only, GO. Disk was at 86%
  with 85 G free, there was no OOM in the last hour, every container was healthy or up, and every co-tenant answered its
  expected status.
- QUIET-HOLD was set at 01:58:28Z. There was no rehearsal container, both suite slots were free, and no test, mutant or
  rehearsal process was running.
- The inert pass (01:33Z to 01:42Z) made 149,372 copies of the package's 55 scripts mode 000, leaving 0 readable.
- `baseline_diff_r44.sh` at 02:00:04Z gave BASELINE PASS: 343 rows exactly and 39 coding rows. The dictation sweep count
  grew from 21077 to 21196 (it may only grow), and `r43_bulk_rate` stayed 0 (it may only fall).

| phase | start | end | what it did (its receipt) |
|---|---|---|---|
| preflight | 02:00:14Z | 02:00:25Z | baseline recorded; no blocking problem (preflight-20261215T020022624332Z.json) |
| image | 02:00:32Z | 02:01:23Z | `cpt-studio:c17aba6df8f6` = sha256:2fa1fba526a0 in 51 s; the requirements layer re-ran (pip against PyPI, 18.5 s, Django 5.2.20), as the runbook expected (image-20261215T020120308493Z.json) |
| converter | 02:01:31Z | 02:01:42Z | release 4.3's converter replaced by the revision's image, no network (converter-20261215T020140165291Z.json) |
| preflight (TAG before-app) | 02:01:48Z | 02:01:59Z | read-only (preflight-20261215T020154284028Z.json) |
| pre_app_r44.sh | | 02:02:11Z | PRE-APP PASS: 52 migrations applied on live and 53 in the image, exactly `dictation.0007_choose_mode` pending; jobs 0, runs 0 (act/pre-app-r44-c17aba6df8f6.log) |
| app | 02:02:21Z | 02:05:17Z | see below (app-20261215T020513660120Z.json) |
| verify | 02:05:25Z | 02:05:36Z | installed c17aba6df8f6 verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy: 2 findings (D27) (verify-20261215T020532495578Z.json) |

What the app phase did:

- Its steps ran at S1 02:02:36.414Z, S2 02:02:40.004Z, S3 02:02:41.903Z, S4 02:02:46.275Z, S5 02:02:55.987Z and S6
  02:05:07.117Z.
- The migration `dictation 0007_choose_mode` ran in one attempt.
- The switch applied at 02:02:42Z and https answered 200. quillmd-cpt went from `994705fe8e61` (STAGE_9151) to
  `5939fd71656a` (STAGE_9150), as declared. Release 4.3's web on 9151 drained in 130.2 s with 0 connections left.
- Install counts: 229 encounters, 140 coded; 0 unknown outcomes; 230 rows in the coding tables; 0 holds; nothing of
  Dictation in flight.
- The stored states were recomputed: 140 encounters read, none changed.
- Dictation is `on` with both modes live under the 2026-12-06 ruling, VENDOR_DELETE is `hold`, and the grants read
  "nothing to grant". The feature settings, billing (off) and coding (live, effort high) each equal release 4.3's.

The phase also reported "1 item for the owner". Its text is the same as release 4.3's, word for word: the installer's
standing note that the Fable coding tables already hold rows (CodeDecision 30, CodingAnswer 21, CodingRound 159,
ExportArtifact 20). It is benign, and nothing is owed.

verify's two TLS findings are the same two that release 4.3's verify named (TLSv1.3 ChaCha20 on cpt and admin, D27).

## Each declared row against what was read

The post-check ran at 02:13:00Z, ten minutes after S4: `post_check_r44.sh` against the declared baseline and the
four-row EXPECTED (`act/post-check-r44-20261215T021300Z.log`).

| declared | read |
|---|---|
| `r42_migrations dictation 6 7` | 6 to 7 |
| `r42_migration_last dictation 0006_link 0007_choose_mode` | 0006_link to 0007_choose_mode |
| `r44_column dictation_dictation.choose_mode absent varchar(10)/not-null/'doctor'::character_varying` | absent to varchar(10), not null, default `'doctor'` |
| `r44_choose_mode_not_doctor absent 0` | absent to 0 |
| nothing else moves | **unexpected differences: 0**, against the reading app ran on (`baseline-r44-pre-app-20261215T020206Z.txt`, sha256 cd9c5383205aaa95); the after reading `baseline-r44-after-20261215T021301Z.txt` |
| clinical counts unchanged | equal to the reading app ran on; nothing of Dictation in flight; no document made since |
| the record equation | holds since S4: list, detail, original, report, bundle, billing and billing_csv each 0 = 0 |
| web and worker on the revision's image | web started at S1 and worker at S4; neither restarted; memory.events oom_kill 0; one gunicorn master and four workers, none started after S3 |
| ingress: quillmd-cpt to STAGE_9150; the quillmd vhost pinned | quillmd-cpt is the revision's stage for 9150 (5939fd71656a); the quillmd vhost is the pinned b3ab66023547; certificates as before; app.quillmd.com still served QuillMD's certificate |
| converter: the revision's image, sealed | 2fa1fba526a0, no network, healthy, read-only, the convert volume alone, no secret in its environment |
| release 4.3's image kept | fece926692ae kept with its revision acd18b7a8eba (the switch-back's way back) |
| the database container untouched | 1c5498b3aacc, started 2026-11-26T06:48:03Z: no restart |
| billing off | the settings as declared; no payment key or file; no billing row |
| Dictation | the seven dictation migrations applied (0007_choose_mode last); its seventeen tables present, each count equal; every practice's switch on; every dictation index valid; release 4.4's column as declared, every dictation `'doctor'`, and its 22 count rows 0; the speech key bound into the worker alone, read-only; 145 sweeps read since the Baseline, the standing counts one set throughout |
| release 4.3's six rows | each a count, equal to the reading app ran on |
| security events | none but the scheduled maintenance's and the dictation sweeps |
| co-tenants | every judged co-tenant at its expected status (4 distinct codes) |
| the phases | image and converter ended ok before app, in order; verify ok after app; no access act, and no secrets, cert or https-vhost act |

## The live check and the first hour

- **The live check** ran `live_check_r44.py --mode live` from 02:13:20Z to 02:13:22Z, with the GI agent's flat file
  passed by path. **69 of 69 checks passed** (`act/live-check-20261215T021320Z/summary.json`). Among them:
  - `GET /api/session` with release 4.3's client header (`customer-2026-12-10`) answered 409 `client_outdated`, and
    with the revision's (`customer-2026-12-09`) 200, so an open 4.3 page reloads once;
  - the shell named this tree's `app.js` (`app.b3fefa6cc76a.js`);
  - `dictation.js` and `dictation.css`, by this tree's hashes, answered 200 and immutable;
  - release 4.3's rows carried: `bulk.js` and `bulk.css` by hash, the "Upload many" link, and `GET /api/bulk` signed
    out treated as `/api/encounters` signed out;
  - the admin host's rows passed.

  The live check sends nothing to `POST /api/dictations/{id}/choose-type` (release 4.3's design: no POST but the
  agent's own sign-in and sign-out). That route's gate is proved by the suite alone.
- **The install finished at about 02:16Z.** QUIET-HOLD was lifted, and the owner was told that CPT Studio is his and
  the members' to use again.
- **The access report at S3 + 1 h** ran `access_report_r44.sh act` at 03:04:05Z, with exit 0.
  - The hour after S3, cpt: 342 requests (2xx 317, 3xx 2, 4xx 23, 5xx 0). 304 of them went to /health/. Among the
    rest were `GET /api/bulk` twice and `GET /api/dictations` twice, and one `POST /login/` and one `POST /logout/`:
    the live check's own sign-in and sign-out.
  - The hour after S3, admin: 44 requests, 5xx 0.
  - /health/ answered 313 times, set aside, 5xx 0.
  - The hour before S1, for context only: cpt 11 requests and admin 13, 5xx 0.
  - Verdict: **none to judge**. The verdict line now names "the new web", which fixes release 4.3's LOW.

## The live walk, and the evidence for Auto's type read

- **The live walk did not run.** The runbook (item 11.9) and the declaration planned the live walk on the made-up
  smoke doctor: an Auto dictation and a table note. The first told message's last line (22:55Z) promised "the live
  walk on the made-up test doctor (about $4)". It cannot run on live:
  - Dictation admits only an active person's account (`dictation/access.py:54-60`, `may_dictate`).
  - The only live credentials the lead's tools hold are the automated review agents'.
  - Release 4.2 met exactly this (D689), and release 4.4's plan did not carry it forward. That is a planning defect,
    and the owner was told at once.
- **It moves to a test copy**, under production verification's law and D689's precedent. But no existing harness can
  run "an Auto dictation and a table note" at the revision as it stands:
  - Lane B's paid labs are pinned to older code.
  - Release 4.2's campaign runner, over the D651 end-to-end harness, is the only harness built to run a revision end
    to end on a test copy. It has not been run at the revision, and as it stands no pair can run there. Its first pair,
    r42-pair-5, halts (exit 3) before the worker starts, because its case V12C names `vein.duplex@2`, which the
    revision no longer offers (it offers @3). That halt is not recorded, so r42-pair-5 stays next and every other pair
    is refused (exit 2) as out of order. It also has no Auto start, no choosing state, no `vein.duplex@3` case, no
    handling of the table review items and no table scorer.
  - A refutation of the plan to extend it found two must-fix items. The coding hand-off's real bound is the $25
    document ceiling, not $3. And its scorer cannot tell a type Auto picked from one the doctor chose.

  The walk stays owed (D935, D936).
- **Auto's type read has never been sent to the provider.**
  - Lane B's paid ledger holds 0 type reads among its 143 real sends (writer first answers 97, text-form re-writes 15,
    checker 28, referee 3).
  - The build log records the read as not measured (BUILD-LOG.md:1736).
  - The package's PAID-CHECKS.md says the lab's spend includes "Auto's type reads". **That is false**, and it is
    corrected here.
  - The read's accuracy, cost and latency are unmeasured.
- **What this means on live**:
  - Auto is the preselected choice on every new dictation, and it has no switch (`dictation.js:1535`). No dictation
    had been made on live at any reading (`dictation_dictation` 0 from 2026-12-14T22:54:48Z to 02:13:01Z), and the
    first hour's access log shows none sent up to 03:02:41Z. So the read's first real run will be whichever comes
    first: a dictation on live, which takes Auto unless the doctor changes it, or the owed paid walk on a test copy.
  - Live is synthetic-only: a dictation starts only after the doctor ticks "This dictation is synthetic. It contains
    no real patient information." (`dictation.js:58`, `:2815`).
  - A refused, failed, declined, too-long, unreadable or unquoted read, a read that names no type or two types, or
    two reads that disagree, ends at "Choose the note type", where the doctor picks. Such a read writes no note
    (`dictation/note/pick.py`).
  - An unknown outcome fails the dictation, as any note send's does. No send of it, the doctor's Write it again
    included, is made until an operator settles the run. Settling does not resume the dictation: the doctor writes it
    again.
  - If both reads agree on a wrong type, a draft is written in that type. What guards it is the writer's own fit
    judgment and the type named to the doctor ("Written as" and the Sign box) before he signs. A misfit the writer
    calls a fit is one of the things the checks cannot catch (`dictation/note/checks.py:306-308`).

## The cost

The install itself cost **none**. It made no provider call and no paid send.

The paid evidence behind the release is lane B's D901: 26 made-up table notes ($12.02). They were measured at B6m's
head `eb327372c`, not at the revision.

- On the paid reads' send paths, `labels.py` and `stage.py` changed after it (+228/-34). They were carried to the
  revision by D921's judgment that no prompt or model moved, only the reads' accounting in failure paths.
- The table note's other code changed too: `checks.py` +316/-90 (among it B6o's change to what a table note prints
  when its labels fail), `views_note.py` +13/-5 and `dictation.js` +72/-15. Those changes were re-checked by free
  replays of D901's 26 stored answers (D910, D916, D919), not by a paid run.
- D921's other stated grounds were rounds 16-18's gate lenses, which found nothing past the $3 ceiling (a free
  review), and the live walk as "a paid end-to-end run of the final code", which did not happen.
- So no paid run of the released code exists, for the table notes or for Auto. PAID-CHECKS.md (lines 30-31) and the
  declaration's paid-carry paragraph (in "Measured before this declaration") say otherwise on this point, and are
  corrected here.

Lane B has spent $36.281295 of its $50 cap, which leaves $13.718705.

## Deviations and findings

- **The live walk, and the paid-evidence sentences of PAID-CHECKS.md and the declaration**: see the sections above.
- **Four told messages, not one** (RUNBOOK item 5). The window moved earlier after the owner's reply (D930), and the
  switch-back limits the first two had lacked were told in the third and fourth (D931).
- **The inert pass replaced a reap.** The runbook says the whole-package copies under `release/scratch/` are reaped
  before the window. Deletion here goes only through the sanctioned reap path, so for the window they were made mode
  000 instead, and the pass verified, as the claude user, that none was readable. Unlike a reap, that leaves the files
  in place, still readable by root. They are reaped at close-out.
- **The rehearsal images are kept, not reaped.** The runbook (item 3, lines 85-86) says the `cpt-r44-test:*` images
  are "reaped with the documented image path" after the act. No such path covers test tags: `prune-rollback-tags.sh`
  covers rollback tags only, and `docker rmi` is denied. They are kept, as release 4.3's were.
- **Two refusals before the window**, both of my own invocations, with nothing read:
  - `pre_app_r44.sh` wanted DECL relative to the act checkout;
  - `decl_actcheck_r44.py` wanted the dated file name, so it was run on a dry copy at its DECL path.
- **OWNER_TOLD named two of the four told messages** in the first fill. Both of its places were corrected to four
  before the checks of record and the commit.
- **A research lens ran `sha256sum` on `studio/fable/credentials.py`** in two trees, against its brief's rule. That is
  a tracked source file (the key loader), and only the digests were printed.

## Known limits (from the declaration; unchanged)

- Auto mode and the table sections have no switch: every practice with Dictation on has them once release 4.4
  serves.
- The switch-back's limits (INSTALL-DELTA rows 4, 6 and 16 to 19) stand as the declaration sets them out. No release
  4.4 Dictation data was switched back, on the test copy or on live.
- The paid figures are lane B's (D901: 26 made-up notes). No real doctor's dictation was paid-checked.
- That Auto mode and the table checker work on a real doctor's words is NOT claimed. Auto's type read is unmeasured
  (above).
- Release 4.3's own limits stand.

## The owner items still open

None from this act. One item is for information only.

- Auto's type read has never run against the real AI. Auto is preselected on every new dictation, so the read's
  first real run will be whichever comes first: a dictation on live, or the owed paid walk on a test copy.
- A failed read falls back to "Choose the note type". Two reads that agree on a wrong type write a draft in that type,
  which the doctor sees named before he signs.
- The owner was told the first at 03:06Z, in a message that also said a misbehaving read writes no wrong note
  (true only of a failed read). The agreeing-wrong case was told at 03:22Z as its correction, and the preselection at
  03:42Z.

## Close-out

- The act checkout `/opt/meddoc-pro/.worktrees/cpt-r44-act-20261215` (detached at D) is **kept**, with its
  `DECLARED_BASELINE.txt` and `EXPECTED.txt`. It is the switch-back's package until the next release's act.
- Retired on both sides with `scripts/retire-branch.sh`, each confirmed with 0 heads on origin and 0 local:
  - `docs/cpt-r44-declaration-20261215`
  - `feat/dictation-tables-auto-20261208`
  - `fix/dictation-tables-r1-20261208` (it was local only)
- Worktrees:
  - the dry checkout was removed; its one untracked file was a byte-identical copy of the committed declaration;
  - the declaration's and the repair branch's worktrees were removed, both clean;
  - lane B's worktree was detached at `1a7aab819` and kept, as the git tree the lane's tools read.
- The rehearsal images `cpt-r44-test:*` are **kept**. `docker rmi` is denied and no sanctioned path covers test tags.
  They are test-only builds and hold no data.
- The session's scratch, including the package's inert copies, is reaped through the sanctioned path after this
  report.

## The receipts, logs and consoles of record, by path

Receipts (`/home/claude/cpt-studio-install-20261023/`):
- `preflight-20261215T020022624332Z.json` (its nginx log `preflight-20261215T020015184025Z-01-nginx-t.log`)
- `image-20261215T020120308493Z.json` (its build log `image-20261215T020033148624Z-01-docker-build.log`)
- `converter-20261215T020140165291Z.json`
- `preflight-20261215T020154284028Z.json` (its nginx log `preflight-20261215T020148323082Z-01-nginx-t.log`)
- `app-20261215T020513660120Z.json` (its migrate log `app-20261215T020221383519Z-01-migrate.log` and its nginx log
  `app-20261215T020221383519Z-02-nginx-t.log`)
- `verify-20261215T020532495578Z.json`

Act logs (`/home/claude/cpt-r44-20261214/release/act/`):
- `act-r44-preflight.log`, `act-r44-image.log`, `act-r44-converter.log`, `act-r44-preflight-before-app.log`,
  `act-r44-app.log`, `act-r44-verify.log`
- `pre-app-r44-c17aba6df8f6.log`
- `post-check-r44-20261215T021300Z.log`, `post-check-app-facts-20261215T021301Z.json`,
  `post-check-made-since-20261215T021303Z.txt`
- baselines: `baseline-r44-before-preflight-20261215T020004Z.{txt,verdict,console}`,
  `baseline-r44-pre-app-20261215T020206Z.txt`, `baseline-r44-after-20261215T021301Z.txt`
- `live-check-20261215T021320Z/summary.json`
- MAIN_DIFF: `main-diff-r44-20261215T010146Z.console`, `main-diff-r44-20261215T013118Z.console`,
  `main-diff-r44-20261215T013147Z.console`; and the declaration's CANDIDATE_TREE reading
  `main-diff-r44-20261214T234517Z.console` (the revision against itself, an identity by design)
- item 8's dry runs: `pre-app-r44-c17aba6df8f6-item8-dry2.log`, `pre-app-r44-c17aba6df8f6-item8-dry3.log`,
  `baseline-r44-pre-app-20261215T010219Z.txt`, `baseline-r44-pre-app-20261215T010348Z.txt` and the
  `decl-actcheck-item8*` folders

Lead consoles (`/home/claude/cpt-r44-20261214/lead/`):
- `window-01-preflight.console`, `window-02-image.console`, `window-03-converter.console`,
  `window-04-preflight-before-app.console`, `window-05-pre-app.console`, `window-06-app.console`,
  `window-07-verify.console`
- `window-baseline-diff.out`, `inert-list.console`, `inert-apply.console`
- `window-08-post-check.console`, `window-09-live-check.console`, `window-10-access-report.console`
- `fill/DECLARATION-filled.md`, `fill/item8/` (item 8's reading and its dry-run outputs)

Decisions: D923, D925 and D927 to D936 in the lane's DECISIONS.md.

## Addendum, 2026-12-15: the owed walk, run on a test copy

Appended after the report merged; nothing above is rewritten. The walk the sections above call owed has now run, on a
test copy, and passed.

**How it ran.**
- **The copy:** a test-only image built by `git archive` of the revision with the installer's build argument, a fresh
  TEST Postgres database, and a synthetic practice holding gastroenterology, vascular surgery (vein) and orthopedic
  surgery. The coding hand-off's paid half was disabled; its code is unchanged since release 4.2.
- **The path:** the app's own web and worker, with the installed speech and AI keys bound read-only into the test worker
  for the pair only.
- **The tool:** copies of release 4.2's campaign runner and the D651 end-to-end harness, extended for Auto, table notes
  and their records, in `/home/claude/dict-walk-r44-20261215`. It was refuted in three rounds before any send: 13
  must-fix findings across the first two were fixed, and the third found nothing serious. Release 4.2's originals stayed
  untouched (their sha256 manifest checked).

**walk-1 PASSED, 08:46:40Z to 08:50:42Z, $1.010781:**
- **V12C-A**, a made-up vein duplex recording started in Auto. Both type reads ran and agreed: PICKED `vein.duplex@3`.
  - The words: 0 errors in 167, and no critical fact heard wrong.
  - The table: all 14 values in the right rows, in dictated order, with no extra row. The spoken self-correction printed
    only its corrected value.
  - The note-blind checker read it, with 0 disputes. The note was signed, and its Word and PDF files passed.
  - Cost $0.410243, of which the two type reads $0.0548.
- **R16A-A**, a made-up knee arthroscopy recording started in Auto: PICKED `ortho.arthroscopy@2`, one line check,
  signed, files passed. Cost $0.600538, of which the two type reads $0.069288.

**What this changes above.** "No paid run of the released code exists" no longer holds. Auto's type read and the table
writer and checker have now run, paid, at the revision: on a test copy, with made-up recordings, never on a doctor's
words.

**Still not measured:**
- the referee and the row items, because no dispute arose;
- the paid coding hand-off, which was disabled.

**A finding, put to the owner.** The table's cells print the writer's cited spans as pieces of the dictated sentence,
for example a Diameter cell reading "it is 6.4 mm". Numbered impression items keep the dictated commas and end ",.".
Every value was right. How a table should read is the owner's call, put to his Fable chat (D950).

**The copy was taken down and confirmed gone:** no labelled container, volume or image was left, and the test database
was dropped. Lane B's paid spend stands at $37.292076 of its $50 cap.

Decisions: D945 to D950.
