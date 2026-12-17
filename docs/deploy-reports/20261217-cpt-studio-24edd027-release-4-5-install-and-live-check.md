# CPT Studio release 4.5 (c17aba6df8f6 to 24edd02775c0): Dictation's table cells and CPT Studio's page warnings installed live on 2026-12-17 - the swap-limit restore, one window, the post-check judged, the live check's signed-out rows and the first hour

**Outcome.** Release 4.5 was installed in one window on 2026-12-17. It brings:

- CPT Studio's page warnings: a PDF or Word document whose pages cannot all be checked against its words shows "Pages to
  check", a code or diagnosis whose quotes could not be checked carries a note, and the PDF report gets a "Page checks"
  section (PR #1579);
- Dictation's table cells: a dictated cell loses stray trailing punctuation, and a value prints in bold where the note
  writer and the table check agree (PR #1578).

It went through the ruled-act door, each phase's receipt read before the next. The blue/green switch ran from 9150 to
9151 at 10:32:27Z: 310 availability samples were taken during it, and none was other than 200. One migration ran, as
declared: studio `0032_codinground_page_facts`, which adds the nullable JSON column `studio_codinground.page_facts`
with no default. Billing stayed off, Dictation stayed on with both modes live, and the clinical counts did not move. The
install cost nothing.

**Three things did not go as planned**, each set out below:

- the window moved two days earlier, to Thursday 10:30-12:30Z, on the owner's own offer;
- the database's swap limit had been reset by the host, so it was restored first, under its own ruled act;
- the post-check ended exit 1 on one stale reader. Its comparison was exact, and the lead judged the reader: there was
  no switch-back. The live check is bound to a passing post-check, so it did not run as packaged. Its signed-out rows
  were made by hand instead: most at 10:45Z, and the rest at 11:56Z, after this report's verifiers found three kinds
  missed and the AMA line matched loosely. Every one passed. Its signed-in rows were not verified on live, and the stay-off was
  lifted on the lead's judgement rather than on a passing live check.

## The revision, the declaration and the citations

- **The revision** is `24edd02775c02c43e18213b54cd3c2068e6f3718`, the merge of PR #1579
  (`feat/r45-cpt-page-warn-20261216`) at 2026-12-17T00:44:43Z, which carries PR #1578's merge (`b6f4517a`). It was cited
  on `main` by full sha and by branch, both views agreeing (read at 2026-12-17T06:10:24Z). Each of these runs ended
  `success`:
  - CI `49944211429`
  - cpt-studio `49944211233`
  - secrets-scan `49944211479`
- **The rehearsal of record** passed at 2026-12-17T03:10:48Z: REHEARSAL PASS, 60 GATE PASS lines and no GATE FAIL, and
  every load sample 200 (`/home/claude/cpt-r45-20261216/rehearsal-1/RESULT.md`).
- **The release-candidate paid test** passed at the revision itself, $4.598912: the page warnings' probes in three pairs
  on a test copy, and Dictation's N07 pair in the paid lab (the declaration's PAID_CHECKS_RESULT).
- **The declaration** is `docs/foundation/mutations/20261217-cpt-studio-release-4-5-install.md`. It was committed as
  `808d5e89` at 09:16:25Z, after item 8's read-only reading at 09:15:03Z. Two read-only verifier lenses then found one
  wrong figure and wording defects in its owner and window text, none in a binding line. The corrected text was
  committed as `26cc5123` at 09:24:43Z, after the dry pre-app gate, the declaration pre-check and the act-check had
  passed again on it. PR #1580 merged it as `6f729d185f4c69c3546c72192b0727d915fb3744` at 09:48:46Z, through
  `scripts/merge-pr.sh`. The merge commit's runs, CI `50024465117` and secrets-scan `50024465162`, each ended `success`
  (by full sha and by branch, read at 10:11:54Z). The pre-push typecheck was skipped by declaration for these docs-only
  pushes, and the one fix push cancelled the PR's own first CI run by declaration.
- **MAIN_DIFF** read three times, each `diff rc` 0 (EQUAL): at 09:08:10Z before the commit, at 09:48:34Z immediately
  before `merge-pr.sh`, and at 09:49:00Z against the merge commit.
- **The held check** read 0 possibly held (2026-12-17T06:09:29Z).
- **Before the act, the owner was told** in three messages, each the last of its turn: at 05:37:46Z (what installs, the Saturday window,
  the money, the switch-back's limits), at 07:14:36Z (two corrections) and at 09:01:53Z (the window moved to Thursday
  10:30-12:30Z, on his offer at 08:57:28Z: "no one is wroking i got none if ku want u can run right now"). No message of
  his objected to a told item.

## The swap-limit restore (its own ruled act, item 8's first step)

The before-told reading at 05:35:49Z, and a read at 09:10:47Z, both read the database's `memory.swap.max` as `max`. The
container's start was unchanged (2026-11-26T06:48:03.550463829Z), so a host daemon-reload had reset it. Release 4.5's
install requires `0`. The restore was declared as
`docs/foundation/mutations/20261217-cpt-studio-db-swap-restore.md`, from 2026-12-11's template (a fifth time), and
committed as `b5264d84` at 09:11:36Z. Its pre-check was re-read at 09:11:54Z:

- memory.current 102,453,248 + memory.swap.current 90,955,776 = 193,409,024 bytes, under the 429,496,729-byte bound;
- jobs_active, jobs_code_active and runs_reserved_or_sending each 0.

The act ran from 09:12:01Z to 09:12:07Z through `scripts/run-ruled-mutation.sh`
(`docker update --memory 512m --memory-swap 512m cpt-studio-db`), exit 0. It was verified at 09:12:16Z:

- `memory.swap.max 0` and `memory.max 536870912`;
- no restart, the image and 512m/512m unchanged;
- the web, worker and converter starts unchanged;
- every declared count identical at 09:12:17Z.

Its ten-minute row was read at 09:22:14Z: the web's log from 09:12:01Z to 09:22:01Z held 23 lines (200 x20, 302 x3)
and no 5xx. Every declared row read as declared.

## The window (2026-12-17, opened 10:30:00Z)

At the opening (10:26Z):

- no new owner message;
- the host read: disk 88% used, 70G free (the one flag); load 0.67 on 40 cores; 25,877 MB available; swap 2,653 MB used;
- no OOM; the containers up - CPT Studio's web and converter, and QuillMD's caddy and postgres, healthy; CPT Studio's
  worker and database (cpt-studio-db) show no health status;
- no rehearsal container and no test copy; both suite slots free; no test, mutation, rehearsal or lab process;
- the co-tenants green.

The preflight report is `docs/preflight-reports/preflight-20261217T102611Z.md` (report-only). The QUIET-HOLD was set.
Every package-script copy had been made mode 000 by the first of two passes (104,745 copies); the second found none still
readable.

At 10:30:03Z `baseline_diff_r45.sh` read BASELINE PASS: 357 rows exactly, the dictation sweep's row grown
27804 -> 27953, and `r43_bulk_rate` 0 -> 0.

Each phase ran through `act_r45.sh` and the ruled-act door, under the declaration's commit `26cc5123` (09:24:43Z). Its
times are the door's 'starting at' and 'FINISHED at'. `pre_app_r45.sh`, read-only, ran on its own before app:

| phase | ran | result |
|---|---|---|
| preflight | 10:30:13Z-10:30:24Z | ok: baseline recorded, no blocking problem |
| image | 10:30:31Z-10:31:02Z | ok: built `cpt-studio:24edd02775c0` = `sha256:1b7dd6f3d916` |
| converter | 10:31:10Z-10:31:21Z | ok: the converter on `sha256:1b7dd6f3d916`, no network |
| preflight (before-app) | 10:31:29Z-10:31:40Z | ok |
| pre_app_r45.sh (not through the door) | 10:31:48Z, its log's start | PRE-APP PASS, read by 10:31:53Z: pending exactly `studio.0032_codinground_page_facts` |
| app | 10:32:03Z-10:35:04Z | ok: migrate, then the switch 9150 -> 9151 (applied 10:32:26.99Z, vhost `5939fd71...` -> `994705fe...`, https 200); 310 availability samples, 0 not 200 |
| verify | 10:35:13Z-10:35:25Z | ok: installed 24edd02775c0 verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy 2 findings (D27) |

The app phase's steps were S1 10:32:19.431Z, S2 10:32:23.039Z, S3 10:32:25.946Z and S4 10:32:30.083Z. Its receipt read
232 encounters, 143 coded, 0 unknown outcomes, 0 holds, and no state changed by the recompute (143 encounters, 89 kept).
It named Dictation's note and speech modes live, and billing off. Its "1 item(s) for the owner" is the standing report
line "the tables of the Fable coding build already hold rows", as in release 4.4's app receipt. The two TLS findings are
TLSv1.3 ChaCha20 accepted on cpt and admin, the same two as release 4.4's verify.

## Each declared row against what was read

`post_check_r45.sh` ran at 10:42:39Z, S4 + 10 min 9 s
(`/home/claude/cpt-r45-20261216/release/act/post-check-r45-20261217T104239Z.log`). It read:

- **The comparison, exit 0.** The four declared rows moved exactly:
  - studio_migrations 31 -> 32;
  - studio_migration_last 0031_codinground_specialty_check -> 0032_codinground_page_facts;
  - r45_column studio_codinground.page_facts absent -> jsonb/null/none;
  - r45_column_set studio_codinground.page_facts absent -> 0.

  Unexpected differences: 0.
- **Health, exit 0.** It served the revision (release digest `f63e6cade8cf4253`), database ok.
- **Co-tenants and ingress, exit 0.** quillmd-cpt is the revision's stage for 9151 (`994705fe8e61`). Both cpt hosts
  are served the cpt-studio certificate, and app.quillmd.com still QuillMD's.
- **Release 1's controls, exit 0.** The converter on the revision's image, no network, read-only. Release 4.4's image
  `2fa1fba526a0` is kept (the switch-back's way back). The database container is as declared, with no restart.
- **Release 2's reads, exit 1.** The one UNEXPECTED line, judged in the next section. The section's other reads passed,
  among them the worker on this revision, started at S4, with no restart.
- **Feature settings, Dictation and billing off, exit 0.** The declared six settings; Dictation's settings and both modes
  live; billing off, with no payment key and no billing row, and no document made.
- **Counts, the record equation and the phases, exit 0.** The clinical counts equal the reading app ran on, and no
  session ended. The record equation holds, and the phases ran in order.

## The post-check's one UNEXPECTED line, judged: a stale reader, no switch-back

The line: "release 4.2's rows: the practices' switch reads {'bariatrics-weight-loss': 'none', 'gastroenterology': 'on',
'neurosurgery': 'on', 'orthopedic-surgery': 'on', 'vascular-surgery-vein': 'on'} (want on for each of the five)".

Live now holds **six** workspaces, two of them in bariatrics-weight-loss. `baseline_r42.sh` prints one `r42_access` row
per workspace, keyed by its category slug: `bariatrics-weight-loss on` and `bariatrics-weight-loss none`. The second
workspace has no Dictation switch row at all. `post_check_r45.sh` builds a {category: state} map from those rows, so the
two bariatrics workspaces collapse into one key and the last row read (`none`) wins. It then wants exactly five keys,
each `on`.

The declared baseline (09:15:03Z), the before-told reading (05:35:49Z) and the after reading (10:42:39Z) hold the same two
rows, the same workspace ids and the same count. The act changed nothing there: release 4.5 runs no access act. Release
4.4's post-check passed on 2026-12-15 with five workspaces, and the sixth was added after it. The `none` workspace is the
new one: an existing practice's latest switch row cannot go back to `none`, and release 4.4's five were all `on`.

**Judged (the lead, `release/reasons/post-check-judgement-20261217T104239Z.txt`): a reader's stale assumption, one
workspace per category, not a change made by the install. No switch-back:** switching back would change nothing in
these rows.

## The live check: not run as packaged; its signed-out rows made by hand

`live_check_r45.py` refuses before any request unless the post-check log's last line is `post-check exit 0`. The
package's run scripts, `live_check_r45.py` and `post_check_r45.sh` among them, are bound by digest in the declaration,
and no package file may change after the commit. So the live check did not run as packaged, and no log was made or edited
to let it.

Its signed-out rows were made by hand instead, GET and HEAD only, with no credentials:

- most at 10:45:20Z and 10:45:36Z (`lead/structural_by_hand.py` and `lead/structural_by_hand2.py`; consoles
  `lead/window-09-structural-by-hand.console` and `lead/window-09b-structural-by-hand.console`);
- the rest at 11:56:25Z (`lead/structural_by_hand3.py`; console `lead/window-09c-structural-by-hand.console`). This
  report's two verifier lenses had found that the first two missed the sign-in page's cookie, the admin console's fonts
  and `/health/` naming no release, and matched the AMA line only by its words "American Medical Association".

Every row passed:

- both hosts' `/health/` 200, status ok, database ok, release digest `f63e6cade8cf4253`, naming no release, HSTS, and
  Server `nginx` with no version;
- cpt `/login/` 200, its `__Host-cptstudio_csrf` cookie Secure, Path=/ and no Domain, and the whole AMA line
  (`studio/ama.py`'s `AMA_LINE`, read from the act checkout's tree);
- the revision's six hashed static files, each 200 and immutable:
  - `app.b814309ebea6.js`
  - `styles.f35d4c411dd3.css`
  - `dictation.c89dd34a1e0a.js`
  - `dictation.44daf502d3e1.css`
  - `bulk.7adaab867d6a.js`
  - `bulk.1d0a0cce8f8f.css`
- the served app.js carrying the words a PDF or Word document coded before the install shows ("...it was coded before
  page checks..."), and the client build `customer-2026-12-16`;
- cpt `/ops/` signed out 404;
- Dictation's gate signed out answering as an unknown path, three pairs alike by status and body sha256;
- `/api/bulk` signed out answering as `/api/encounters`;
- admin `/` 302 to `/login/`; `/login/` 200 with the whole AMA line and the console's four fonts by hashed names, each this
  tree's file, 200 and immutable; `/ops/people` 302 to the sign-in; and `/api/session` 404.

**Not verified on live:** the agent's signed-in rows, as `live_check_r45.py` makes them:

- the agent's sign-in (302 to /) and its `__Host-cptstudio_session` cookie (Secure, HttpOnly, Path=/, no Domain);
- `GET /api/session` (200, no key for Dictation, release 3's and release 4's keys, billing null), and release 4.4's client
  header answering 409 `client_outdated` with a session;
- the signed-in page shell:
  - no Dictation link, and its Permissions-Policy;
  - its session's keys, and billing null;
  - its hashed names;
  - the review dialog's hidden page paragraph;
  - the "Upload many" link and the AMA line;
- the agent's Dictation gate and its bulk read;
- `/api/billing` and `/api/billing/activity.csv` answering 404 with billing off, and `/ops/` and `/ops/billing` as the
  member, each 404;
- the sign-out (302 to /login/) and the ended session's replay (401).

The new web's log from 10:32:00Z to 10:45:59Z (`lead/web-log-after-switch-1.txt`) held 387 lines and no 5xx (200 x359,
302 x13, 401 x4, 404 x11). The four 401s and eight of the 404s are the by-hand probes'. The other three 404s are the
installer's own admin `/api/session` reads (at 10:32:23Z and 10:32:28Z in app, and at 10:35:17Z in verify).

The QUIET-HOLD was removed at 10:46Z. The owner was told at 10:46:41Z that CPT Studio is his and the members' to use,
with the sixth practice's Dictation switch as a note.

## The first hour

`access_report_r45.sh act` ran at 11:32:58Z, S3 + 1 h (`lead/window-10-access-report.console`), and ended exit 0. It
read the new web's first hour from S3, 10:32:25Z to 11:32:25Z:

- **5xx:** none, to `/health/` or to any other request.
- **cpt:** 330 requests (2xx 317, 4xx 13, 5xx 0). Besides `/health/` (311), every request was one of the lead's signed-out
  probes, and no document was viewed.
- **admin:** 40 requests (2xx 15, 3xx 20, 4xx 5, 5xx 0).
- **`/health/`,** set aside from the 5xx count (it is inside the host counts above: cpt 311, admin 10): 321 requests, no
  5xx.
- **The hour before S1** (context only): no 5xx.

Every check of the install has now run and passed, or been judged, except the live check as packaged: its signed-in rows
are unverified.

## The cost

The install made no AI call and cost nothing. Release 4.5's paid evidence is the release-candidate paid test at the
revision, $4.598912. Billing is off.

## Deviations and findings

- **The window moved** from Saturday 2026-12-19 02:00-03:00Z to Thursday 2026-12-17 10:30-12:30Z, on the owner's offer.
  The declaration names both windows (STAY_OFF_FROM and WINDOW are the third told message's own words).
- **The swap limit** was found reset at item 8's first step, and restored under its own ruled act before item 8's
  reading. The lead's before-told reading at 05:35:49Z had already read `max`, unnoticed then and by the fill that used it
  afterwards. Item 8 read it first, as the runbook asks.
- **FINDING - the post-check's release-2 reads assume one workspace per category.** They keep one switch row per
  category: whichever is read last, since `baseline_r42.sh` orders the rows by category alone. Then they want five, each
  `on`. Here the last bariatrics row read was `none`, so they failed on a state the act did not touch. Had it been read
  first, they would have passed and hidden it. The next package should key the switch rows by workspace and hold them to
  the baseline's own rows. Until then, the live check's gate stops the live check on any install where live's workspaces
  span other than five categories, or where a shared category's last-read switch row is not `on`.
- **The install was called finished without a passing live check.** RUNBOOK-r45.md item 11.10 removes the QUIET-HOLD
  "after the live check passes", and the declaration's validation lists "live check exit 0". The lead removed the hold at
  10:46Z on the judged post-check and the by-hand signed-out rows, as the declaration's stop condition allows once judged.
- **The live check's signed-in rows are unverified** on this install (above). The by-hand reads covered its signed-out
  rows, three kinds of them and the whole AMA line only at 11:56Z, after this report's verifiers found them missed. The new web log and the access
  report cover the first hour's errors.
- **The finished message overstated the by-hand reads.** It told the owner at 10:46:41Z "I made all its signed-out checks
  by hand, and they passed", when three kinds had not yet been made and the AMA line had been matched only by its
  words. They were made at 11:56Z and passed. He was told a correction at 11:59:08Z that named two of the three kinds,
  the cookie and the fonts. The third, `/health/` naming no release, and the whole AMA line are named to him with this
  report.
- **Three of the window's phase times** were first recorded (D1043) from the lead's shell clock or a receipt rather than
  the door's: the converter's and the before-app preflight's starts, two seconds early, and verify's, one second late.
  This report gives the door's times.
- **The declaration's text needed a second commit** before the act: one wrong figure (the whole message's length and
  sha256 given as the pasted Fable answer's) and wording, found by two verifier lenses. No binding line changed.

## Known limits (from the declaration; unchanged)

The declaration's Known limits stand as written, among them:

- the page check's UNCOVERED limit: a quote cited from a hidden text layer under 50 characters, or with fewer characters
  than the page shows outside its header and footer, gets no note. Where the picture rules also miss the page, there is
  no warning either, so the document can read as checked. The declaration names this limit by its rule (R45-RR-1); the
  threshold and the no-warning half are the first told message's words;
- the switch-back's limits (INSTALL-DELTA rows 21 and 22);
- the paid figures being the labs' made-up documents.

## The owner items still open

- The sixth workspace, the second bariatrics-weight-loss practice, has no Dictation switch row: Dictation is off for it,
  as it was before the install. Switching it on is a separate access act, his to ask for.

## Close-out

At this report's commit:

- the declaration branch `docs/cpt-r45-declaration-20261217` was retired on both sides with `scripts/retire-branch.sh`
  (11:34Z);
- removed: the declaration's worktree, the dry checkout `cpt-r45-act-20261217-dry`, and release 4.4's act checkout
  `cpt-r44-act-20261215`;
- kept:
  - release 4.5's act checkout `/opt/meddoc-pro/.worktrees/cpt-r45-act-20261217`, detached at `6f729d18`, for a
    switch-back, with its `DECLARED_BASELINE.txt` and `EXPECTED.txt`;
  - the rehearsal images `cpt-r45-test:c17aba6df8f6` and `cpt-r45-test:24edd02775c0`;
  - release 4.4's image `2fa1fba526a0`, the switch-back's way back.

To follow this report: the package's inert copies (104,745 files, mode 000) and the session's scratch are reaped
through the sanctioned path (`scripts/reap-session-scratch.sh`), and this report's own branch is retired after its
merge.

## The receipts, logs and consoles of record, by path

- Receipts (`/home/claude/cpt-studio-install-20261023/`):
  - `preflight-20261217T103020357796Z.json` (its log `preflight-20261217T103013968204Z-01-nginx-t.log`)
  - `image-20261217T103059566375Z.json` (its log `image-20261217T103032131391Z-01-docker-build.log`)
  - `converter-20261217T103119122242Z.json`
  - `preflight-20261217T103134978877Z.json` (its log `preflight-20261217T103129521836Z-01-nginx-t.log`)
  - `app-20261217T103500479965Z.json` (its logs `app-20261217T103203351697Z-01-migrate.log` and
    `app-20261217T103203351697Z-02-nginx-t.log`)
  - `verify-20261217T103520880453Z.json`
- The act's logs (`/home/claude/cpt-r45-20261216/release/act/`):
  - `act-r45-preflight.log`, `act-r45-image.log`, `act-r45-converter.log`, `act-r45-preflight-before-app.log`,
    `act-r45-app.log`, `act-r45-verify.log`
  - `pre-app-r45-24edd02775c0.log`
  - `post-check-r45-20261217T104239Z.log`
  - `baseline-r45-pre-app-20261217T103148Z.txt` and `baseline-r45-after-20261217T104239Z.txt`
  - `main-diff-r45-20261217T090810Z.console`, `main-diff-r45-20261217T094834Z.console` and
    `main-diff-r45-20261217T094900Z.console`
- The lead's consoles (`/home/claude/cpt-r45-20261216/lead/`):
  - `window-00-open-read.console`, `window-baseline-diff.out`, `window-01-preflight.console` to `window-07-verify.console`,
    `window-08-post-check.console`, `window-09-structural-by-hand.console`, `window-09b-structural-by-hand.console`,
    `window-09c-structural-by-hand.console` and `window-10-access-report.console`
  - `structural_by_hand.py`, `structural_by_hand2.py` and `structural_by_hand3.py` (the by-hand reads)
  - `web-log-after-switch-1.txt` (the new web's log, 10:32:00Z to 10:45:59Z)
  - `inert-apply-1.console` and `inert-apply-2.console` (the two inert passes)
  - `swap-restore-20261217/` (the restore's pre-check, act, verification and ten-minute row)
  - `fill/item8/` (item 8's reading, the dry gates and the declaration's versions)
- The post-check judgement: `/home/claude/cpt-r45-20261216/release/reasons/post-check-judgement-20261217T104239Z.txt`.
- The act checkout, kept for a switch-back: `/opt/meddoc-pro/.worktrees/cpt-r45-act-20261217`, detached at `6f729d18`.
