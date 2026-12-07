# CPT Studio release 4.2 (340f7c4cadce to 44653d9de10b): Dictation Studio installed live on 2026-12-07 - two windows, and the live check

**Status: INSTALLED.** Release 4.2 serves cpt.quillmd.com and admin.quillmd.com since the blue/green switch of
2026-12-07T16:47:40Z (S3). Dictation Studio is switched on in all five practices (gastroenterology, neurosurgery,
orthopedic-surgery, vascular-surgery-vein, bariatrics-weight-loss), its speech and note sends live under the owner's go
(docs/foundation/rulings/2026-12-06-dictation-studio-live.md), synthetic patients only, at most $3 of sends a dictation.
The post-check passed (exit 0), the live check passed 59 of 59, and the first hour from S3 served no 5xx on either host.

The release took two windows. The first (10:30-13:30Z) ran every phase before app and then stopped itself at the
pre-app check on a stale gate (D759); nothing of app ran, and release 4.1 kept serving. The gate was repaired, proven on
live read-only, tested, reviewed in two rounds, and the second declaration - reviewed too - was installed in the second
window (16:30-18:00Z). The record of every decision is the lead's decisions file, D697 to D770.

## The revision, the declarations and the citations

- **Revision** `44653d9de10b4509b3cfdd25dfc1c0e489ebec35` (#1565's merge on main, D734: the automatic write again of an
  EMPTY note answer, sent in the text form). Its runs by full SHA and by branch (read 2026-12-07T09:12:49Z,
  act/r42-act/ci-citation-20261207T091249Z.txt): cpt-studio (push) run 47776679364, CI (push) run 47776679374,
  secrets-scan (push) run 47776679305 - each completed/success, attempt 1, no failed attempt.
- **The pair replaced**: release 4.1, `340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6` (D672), its web on 127.0.0.1:9151.
- **The first declaration** - docs/foundation/mutations/20261207-cpt-studio-release-4-2-install.md, committed
  `4e380efce23ceaba5f727f5afd73ff37aaadb219` (PR #1566), sha256 first 16 `942f2da93cee0340`; PR runs CI 47808072669 and
  secrets-scan 47808072782, success; merged by scripts/merge-pr.sh at 11:36:35Z as
  `696455925537da41350a351455b7a50a9763fb82`, its runs CI 47811801391 (11:36:37Z to 12:08:31Z) and secrets-scan
  47811801173, success, attempt 1, by full SHA and by branch (act/r42-act/ci-merge-final-*.txt).
- **The second declaration** - the same path's second version, committed `1c426a30bd834136e86bf4531e010a9db9193b49`
  (PR #1567), sha256 first 16 `aa276ee3267e192c`; PR runs CI 47857579628 and secrets-scan 47857579742, success, attempt 1
  (act/r42-act/ci-pr1567-*.txt); merged by scripts/merge-pr.sh at 16:08:03Z as
  `109539d9a1cf3d8b6162941095390b0ebfe4d9b3`, which holds the checked text byte for byte; its runs CI 47862612999
  (16:08:06Z to 16:40:39Z) and secrets-scan 47862612988, success, attempt 1, by full SHA and by branch
  (act/r42-act/ci-merge2-final-*.txt).
- **MAIN_DIFF** (main_diff_r42.sh, the line after `diff rc`), 0 every time: the first declaration's readings at
  09:03:25Z, 11:36:16Z and 11:36:37Z; the second's at 15:09:13Z, 16:07:37Z and 16:08:06Z (act/main-diff-r42-*.console).
- **Held declarations** (DEPLOYMENT_RUNBOOK 2.5): held_check_r42.sh at 08:48:10Z and again at 15:08:53Z, byte-identical
  outputs - four READ IT lines (the QuillMD front page's nginx file; three executed swap restores), each judged not held.

## The first window (2026-12-07 10:30Z to 13:30Z) and D759

The owner was told in three messages (D746, D748, D751) and stayed off from 09:00Z. Item 8's baseline was read at
11:13:39Z. Every phase before app ran under the first declaration and ended exit 0 - the act logs' start and end lines (secrets,
image, converter, cert and https-vhost kept since as act-r42-<phase>.decl-942f2da93cee0340.log; the two preflights under
their own names, act-r42-preflight.log and act-r42-preflight-after-vhost.log; the key check's time from its console,
key-check-r42-20261207T123433Z.console):

| phase | start | end | what it did (its receipt) |
|---|---|---|---|
| preflight | 12:34:14Z | 12:34:25Z | read-only (preflight-20261207T123421441110Z.json) |
| key check | | 12:34:33Z | KEY CHECK PASS (key-check-r42-20261207T123433Z) |
| secrets | 12:34:45Z | 12:34:51Z | the speech copy created, 12:34:46Z to 12:34:49Z (secrets-20261207T123449921131Z.json) |
| image | 12:35:02Z | 12:35:33Z | cpt-studio:44653d9de10b = sha256:67be05b3d347 (image-20261207T123528121178Z.json) |
| converter | 12:35:43Z | 12:35:55Z | release 4.1's converter replaced, healthy by 12:35:52Z (converter-20261207T123552253660Z.json) |
| cert | 12:36:05Z | 12:36:16Z | the lineage kept (cert-20261207T123610811870Z.json) |
| https-vhost | 12:36:17Z | 12:36:28Z | quillmd-cpt from release 4.1's stage 57e1bec0 to STAGE_9151 994705fe, 12:36:18Z to 12:36:23Z (https-vhost-20261207T123623966189Z.json) |
| preflight (after-vhost) | | 12:36:47Z | read-only (preflight-20261207T123641531116Z.json) |

pre_app_r42.sh then stopped at 12:36:55Z (exit 7; act/pre-app-r42-44653d9de10b.log): the reading equal to the declared
baseline, and `PRE-APP STOP: encounters_round_state_outside_eight 1`. That row is release 2's (baseline_r2.sh, the
eight states of its day, R2-19), carried unchanged into release 4.2's gates. Read-only at 12:43:15Z
(act/r42-act/round-states-20261207T124315Z.txt; a first read at 12:40:56Z was printed in the lead's session, not kept): the one encounter was in `other_specialty` - one of the revision's ten states
(studio/state.py LABELS; D572's specialty check added other_specialty and not_coded) - and no encounter with a round
was outside the ten. The gate had no by-hand path and a new version of the declaration would have read the same 1, so
the act ended there (D759): no app, no access act. The resting state was read structurally at 12:42Z - both hosts'
/health/ 200 with release 4.1's digest, /dictation/ 404, the revision's converter healthy, the co-tenants as expected -
and the owner was told in one line that CPT Studio was his and the members' to use again.

**The lesson, carried in the runbook:** a gate over a set copied from an earlier release misread a state the serving
code labels; and item 8's list of gates was a hand copy of the pre-app gates that left this one out, so the declaration
was committed with a baseline the pre-app check would always refuse.

## The repair, its proofs and the reviews (D760 to D766)

- **pre_app_r42.sh alone among the act's scripts changed** (5746003364b4c414): step 1's throwaway container of the
  image also prints `STATES <sorted state.LABELS keys>` - the image's own module, imported offline; it is read as
  exactly one line, a non-empty JSON list, no repeat, each `[a-z][a-z0-9_]{0,31}`, else a read that failed and no query
  made. Step 4 counts, read-only, the encounters with a round whose stored state is none of them, a NULL outside; any
  row is a stop naming them. Release 2's eight-state row stays in the reading and is judged by its value nowhere.
- **Proven on live, read-only, with the script's own query text**: the image's ten gave no row; release 2's eight gave
  `other_specialty 1` (D759 reproduced); the ten without `ready` gave `ready 119`. The image printed the ten offline.
- **Tests**: tests/t_pre_app_r42.py 88 checks, the round-state call pinned byte for byte to the call measured on live;
  mutants PR1 to PR16 caught, each by its rule's own check. The package suite at the final package: 16 of 16 tests,
  1309 of 1309 checks (scratch/test-work-20261207T141502Z, summary sha256 6d2839a38dd3d659). Mutation proofs: the
  whole batch before the repair 176 of 176; at the repaired package every mutant of a changed file or judged by
  t_pre_app or t_docs, 45 of 45; every mutant judged by t_docs or of RUNBOOK-r42.md at the final package, 22 of 22.
- **The runbook**: item 8 now runs pre_app_r42.sh itself against the filled draft before the commit (a dry run in a
  throwaway checkout), and checks the declaration's own text as act_r42.sh, post_check_r42.sh and walk_check_r42.sh will
  read it - the lead's act/r42-act/decl_precheck.sh and decl_actcheck.py, the latter running act_r42.sh's own
  declaration blocks, cut verbatim at its digest, for every phase in both locales.
- **Review round 1** (six read-only lenses, 21 findings): no defect in the gate; the tests could not see a changed query
  or container code, so both were pinned; the item-8 checks of the declaration's text added. **Review round 2** (two
  lenses, 6 findings, none in the package's scripts): the item-8 tools made exact; the continuation's declared outcomes
  written (secrets present, https-vhost re-verified). **The second declaration's review** (two lenses, 16 findings,
  each verified): 21 repairs to the text - the continuation's own behaviour everywhere the first window's was left,
  the receipts' times, the told words recorded exactly - and two corrections told to the owner before the commit.

## The second window (2026-12-07 16:30Z to 18:00Z)

**The telling** (RUNBOOK item 5): one message at 14:24:07Z (D762; transcript line 57832, 4159 characters) - the new
window, the stay-off from 15:15Z as no use at all, and item 5's words; the owner's reply at 15:06:12Z, verbatim: "No one
is working with cpt tho you can isntall when ever you want" (not an objection); the lead's answer at 15:13:00Z (the told
times kept: the declaration's commit and its two CI runs bound the start); a correction at 15:41:43Z (D765; transcript
line 58417) - undoing the write again takes two reverts, not one, and it is his to object to; coding measured at the
revision $0.45 to $0.69 a note; and every word of item 5 the first message had left out. No reply since.

**Item 8 and the checks before the commit**: item8.sh at 15:16:30Z - the swap limit 0 / 536870912, baseline_r42.sh
`read_at 2026-12-07T15:16:31Z` (against the first declaration's baseline only the set-aside rows moved), the
co-tenants as expected, the database container unchanged (started 2026-11-26T06:48:03Z); ITEM 8 PASS. The filled text:
decl_precheck.sh PASS, decl_actcheck.py 18 of 18, the pre-app dry run PRE-APP PASS (15:17:52Z, and again on the final
text at 15:42:51Z), key_check_r42.sh KEY CHECK PASS (15:18:01Z).

**Item 10** (begun at 16:08Z, D767; the window's opening from 16:44Z, D768): at 16:08Z the act checkout
`/opt/meddoc-pro/.worktrees/cpt-r42-act-20261207` made again, detached at the merge commit 109539d9a (the first window's
removed, clean), and DECLARED_BASELINE-w2 (byte-identical to item 8's reading) and EXPECTED-w2 (the same 29 rows as the
first declaration's) written from it; from 16:44Z the preflight report (docs/preflight-reports/
preflight-20261207T164410Z.md: disk 89%, swap full, 27 GB free, no OOM); QUIET-HOLD set; no test copy, rehearsal
container or test process; the inerting (below, Deviations); baseline_diff_r42.sh BASELINE PASS at 16:44:24Z.

**Item 11, as a continuation under the second declaration** - every phase exit 0, the first window's secrets, image,
converter, cert and https-vhost logs kept as `.decl-942f2da93cee0340.log`, the preflight and pre-app logs under new TAGs:

| phase | end | what it did (its receipt) |
|---|---|---|
| preflight (TAG w2) | 16:44:44Z | read-only (preflight-20261207T164440485971Z.json) |
| key check | 16:44:50Z | KEY CHECK PASS (key-check-r42-20261207T164450Z) |
| secrets | 16:45:05Z | the speech copy present, as declared (secrets-20261207T164503579456Z.json) |
| image | 16:45:40Z | the same image, sha256:67be05b3d347 (image-20261207T164536337616Z.json) |
| converter | 16:45:59Z | already runs the image, sealed and healthy: kept, as declared (converter-20261207T164554757527Z.json) |
| cert | 16:46:12Z | the lineage present (cert-20261207T164606718195Z.json) |
| https-vhost | 16:46:24Z | already_installed true, replaced null: re-verified, as declared (https-vhost-20261207T164619589568Z.json) |
| preflight (TAG w2-after-vhost) | 16:46:49Z | read-only (preflight-20261207T164644551625Z.json) |
| pre_app_r42.sh (TAG w2) | 16:47:07Z | PRE-APP PASS; the round-state gate on the image's ten (act/pre-app-r42-44653d9de10b-w2.log) |
| app | 16:50:14Z | the six dictation migrations (one attempt) and the blue/green switch 9151 to 9150 (app-20261207T165012085819Z.json) |
| verify | 16:50:37Z | installed 44653d9de10b verified; co-tenants and app.quillmd.com unchanged; billing off (verify-20261207T165033009637Z.json) |
| access-gastroenterology | 16:51:11Z | dictation-access on, workspace ac7def49-... (manage-20261207T165107037043Z.json) |
| access-neurosurgery | 16:51:35Z | on, c19e918c-... (manage-20261207T165131226683Z.json) |
| access-orthopedic-surgery | 16:51:48Z | on, 49680997-... (manage-20261207T165143797701Z.json) |
| access-vascular-surgery-vein | 16:52:13Z | on, a5aee3c0-... (manage-20261207T165208943304Z.json) |
| access-bariatrics-weight-loss | 16:52:25Z | on, 187a392d-... (manage-20261207T165221633803Z.json) |

App's switch steps: S1 16:47:35.255Z, S2 16:47:38.876Z, S3 16:47:40.432Z, S4 16:47:44.759Z, S5 16:47:54.472Z, S6
16:50:06.123Z. Availability: 302 samples at 0.5 s from S1 to 16:50:06Z, every one 200 (releases seen ad4e28978a9734a7,
then ebeb7f3a9d1a3c62). The drain of 9151: 121 samples over 130.8 s, no connection left. 0 unknown outcomes not
reconciled. Each access act's receipt was read before the next: ok, exit 0, its practice's workspace id and
`--access on`, by Kasra Rayat with its reason file.

## Each declared row against what was read

- **Expected changes, per phase**: each as declared for the continuation - secrets present, the image the same, the
  converter kept, the lineage present, the stage re-verified with no write or reload; PRE-APP PASS before app.
- **Database deltas against the reading app ran on** (the post-check, act/post-check-r42-20261207T165828Z.log): all 29
  exactly - r42_access none to on for each of the five practices; r42_content_types dictation 0 to 17;
  r42_permissions 0 to 68; r42_indexes 0 to 61; r42_migrations 0 to 6 with 0006_link last;
  r42_security_events dictation.access_set 0 to 5; the seventeen dictation tables absent to counted
  (dictation_dictationaccess 5, every other 0); studio_workerbeat 1 to 2 (the worker's dictation loop row).
- **Nothing else moved**: the post-check's comparison exit 0; its other sub-checks (health, co-tenants, ingress,
  release 1's controls, release 2's reads, feature settings, dictation, billing off, counts, record equation, phases)
  each exit 0.
- **Clinical counts**: app's install counts 229 encounters, 140 coded; the states recomputed at S6 for 140 encounters,
  none changed (89 without a round kept); no dictation, segment, hold or vendor copy existed.
- **nginx since the act began**: nothing buffered to a temporary file; 468 access lines, each with a request id.

## The live check and the first hour

- **The live check** (RUNBOOK 11.10; live_check_r42.py --mode live, the GI agent's flat credentials by path, the
  passing post-check log): 59 of 59 checks, 16:58:59Z to 16:59:01Z (act/live-check-w2-20261207T165859Z/summary.json).
  The owner was told at about 16:59Z that the checks had finished and CPT Studio was his and the members' again, the
  first hour's reading still to come; QUIET-HOLD removed.
- **The first hour** (RUNBOOK 11.13; access_report_r42.sh act at 17:49:14Z, exit 0;
  act/r42-act/console2-access-report.txt): from S3 to 17:47:40Z, 0 5xx for every request but /health/ - cpt 377
  requests (2xx 353, 3xx 4, 4xx 20), admin 43 (2xx 18, 3xx 20, 4xx 5); /health/ 317 with no 5xx. Read by hand: after
  the told line a person used CPT Studio - the encounter list (12), session activity (7), and Dictation's routes
  - /dictation/ 3 and /api/dictations 4 besides the live check's own two 404s on each (the hour's totals 5 and 6); both
  GET /dictation the live check's - no dictation was recorded in the hour. The owner was told the result in one line.

## The cost

The act sent nothing paid: no dictation was made, and no coding ran during it. The paid checks before the act -
PAID-CHECKS.md, the ledgers under /home/claude/dictation-studio-20261126/e2e/ledger/ - came to $15.1507 by the
harness's programme total and **$26.3952 true** ($26.39520808: the $11.053216 of the lab's 52 sends and D699's
$0.191264 added), against D739's $45 cap.

## Deviations from the runbook

1. **The first window's inerting** (D758): the runbook's find over /tmp/claude-1000 was still walking when the window
   had to proceed; a targeted pass verified the release folder clean and the full walk ran on in the background.
2. **The second window's inerting**: the full pass and its verifying find ran ahead of the window (14:22:50Z to
   16:02:16Z: 0 readable copies), a targeted pass at 16:08Z over everything made since covered the package's scratch and
   act folders (0), and the session scratchpad's pass - no file but two text helpers written there since the walk -
   ended at 16:58Z with 0, after the act had begun.
3. **The first window's act ended on a PRE-APP STOP that the runbook's way on could not pass** (a new version of the
   declaration would have read the same row): the package was repaired between windows and a second declaration
   committed through a PR, instead of a version committed in the act checkout.
4. **The first telling of the second window** said one revert undoes the write again (two are needed) and gave the
   coding cost from an earlier round; corrected to the owner in one message before the commit (D765).
5. **Stray bytecode in the package**: the lead's own syntax checks and one lens's import wrote tests/__pycache__ files
   into the package folder; the package's docs test caught each, and they were removed before any proof was cited.

## The owner items still open

- Before any real patient: the ElevenLabs enterprise contract with a BAA and Zero Retention Mode, and a separate
  Anthropic HIPAA organization - neither in place; lifting SYNTHETIC_ONLY is his decision.
- Recommended, not a gate for synthetic dictations: "Data use" switched off in the ElevenLabs account; the key narrowed
  (speech-to-text only, a credit limit, this server's address).
- The speech key's copy in /etc/cpt-studio stays unless he decides otherwise (class d).
- Item (c) - a person's account for a live dictation - was withdrawn by D689: the full walk is the AI-voice campaign on
  the test copy, and live verification stays structural.
- Tables in notes are a product addition after go-live unless he says otherwise (D688).

## Follow-ups (D713's triage: none can put wrong text in a note or lose one, spend past a limit, expose data, break the install or the rollback, or break somebody else's work)

From the package's BUILD.md ("Follow-up (D713)", ten items): walk_check_r42.sh expects one write_note run; nothing
but the runbook stops a third paid pair at the revision; held_check_r42.sh's header names the range's PRs by hand; old
records say "the re-point"; the true totals are sums of rounded parts; rehearsal_r42.sh's header names #1563's merge
as r1; t_rehearsal finds the again step's stop as a substring; two mutants' reports; RP2-1's pin sites are a hand-kept
list; the paid harness's driver test was not run at the $45 cap. From D734's refutation (14, all minor): the queueing
count reaching the vendor's free count endpoint after access closed; the template gate's better_template arm; stale
docstring words; queueing count rows under the first job; several unpinned readings.

From the D759 reviews, kept for the next package:

- **L4-1, L4-3**: baseline_compare_r42.py's coding-row classifier is release 3's and does not know release 4.1's
  specialty check, so a member's Review again, Code it or retry during a stay-off is BASELINE DIFFERS (fail-closed;
  the stay-off was told as no use at all). Rebuild the classifier from the serving release's code.
- **C8-L5-1**: r42_access and r42_workspace_id are keyed by category, not by workspace; a sixth workspace in a category
  would make the post-check's verdict depend on row order (held at item 8: five workspaces, one a practice).
- **L3-1, L3-2**: act_r42.sh should bind all eleven package scripts and every access id at every phase (held at item 8).
- **L3-3, L3-4**: a check-only arm of act_r42.sh for item 8, in place of the lead's decl_actcheck.py.
- **L6-2, L6-3**: an evaluating stub for the round-state query in tests/t_pre_app_r42.py (today a byte-for-byte pin of
  the call measured on live).
- **L8-1**: post_check_r42.sh binds ACT_STARTED to the earliest image log, a continuation's kept one among them; a
  second window 15 or more days after the first could not pass its nginx read (logrotate keeps 14).
- **Process**: the inerting find over /tmp/claude-1000 takes 50 minutes and more; a lens round needs the package's
  folders unwritable too (an import writes __pycache__).

## Close-out (2026-12-07, after the act)

- **Retired**, locally and on origin: docs/cpt-r42-install-declaration-20261207, docs/cpt-r42-install-declaration-2-20261207
  and feat/cpt-r42-dictation-on-20261206 (#1563).
- **Removed**: the suite worktree /opt/meddoc-pro/.worktrees/cpt-r42-suite-20261207 (clean, at the revision; the
  declarations name it as where the walk test ran - its log /home/claude/s42out/rerun/node-test_walk.log stays) and item
  8's dry checkout cpt-r42-act-20261207-dry. The act checkout cpt-r42-act-20261207 stays for the incident path.
- **Dropped**: 41 test databases of this session's runs on the test Postgres (no connection; plain DROP).
- **Shredded** through scripts/reap-session-scratch.sh, each file staged into the session scratchpad by rename:
  /home/claude/s42 (the revision's whole-tree archive the full suite ran on - its logs in /home/claude/s42out stay) and
  both rehearsal folders' build/ trees (repository snapshots); 425 PDF and DOCX files - the paid pairs' signed-note
  exports, the build lanes' and the suites' test uploads, two review dumps: synthetic, and filled exports by the house
  rule; and, as root in a throwaway container, the rehearsals' synthetic key files and two cookie jars. None refused,
  none failed.
- **Kept**: every log, reading, receipt, console and record this report names; the paid campaign's ledgers and records.
- **Still open**: the Dictation build workspace (/home/claude/dictation-studio-20261126, 7.6 GB - repository snapshots of
  review and lane runs, synthetic voice recordings, rendered pages) and the package scratch's bulk (26 GB): a sweep with
  a keep-list of the cited evidence first.

## Every receipt, log and console, by path

Receipts (/home/claude/cpt-studio-install-20261023/): preflight-20261207T123421441110Z.json,
secrets-20261207T123449921131Z.json, image-20261207T123528121178Z.json (and 123502858083Z-01-docker-build.log),
converter-20261207T123552253660Z.json, cert-20261207T123610811870Z.json (and 123605806668Z-01-certbot.log),
https-vhost-20261207T123623966189Z.json (and 123618096642Z-01-nginx-t.log), preflight-20261207T123641531116Z.json, the
preflights' 123415046859Z- and 123636342464Z-01-nginx-t.log - the first window; preflight-20261207T164440485971Z.json (and 164434007228Z-01-nginx-t.log), secrets-20261207T164503579456Z.json,
image-20261207T164536337616Z.json (and 164515147496Z-01-docker-build.log), converter-20261207T164554757527Z.json,
cert-20261207T164606718195Z.json (and 164601617760Z-01-certbot.log), https-vhost-20261207T164619589568Z.json,
preflight-20261207T164644551625Z.json (and 164638697223Z-01-nginx-t.log), app-20261207T165012085819Z.json (and 164718068625Z-01-migrate.log, -02-nginx-t.log),
verify-20261207T165033009637Z.json, manage-20261207T165107037043Z.json, manage-20261207T165131226683Z.json,
manage-20261207T165143797701Z.json, manage-20261207T165208943304Z.json, manage-20261207T165221633803Z.json (each with its
-01-dictation-access.log) - the second.

Act logs and readings (/home/claude/cpt-r42-20261205/release/act/): act-r42-{secrets,image,converter,cert,https-vhost}.decl-
942f2da93cee0340.log and act-r42-preflight.log, act-r42-preflight-after-vhost.log (the first window);
act-r42-preflight-w2.log, act-r42-{secrets,image,converter,cert,https-vhost}.log, act-r42-preflight-w2-after-vhost.log,
act-r42-app.log, act-r42-verify.log, act-r42-access-{gastroenterology,neurosurgery,orthopedic-surgery,
vascular-surgery-vein,bariatrics-weight-loss}.log (the second); pre-app-r42-44653d9de10b.log (the STOP),
pre-app-r42-44653d9de10b-item8-dry.log and -item8-dry2.log (item 8's dry runs), pre-app-r42-44653d9de10b-w2.log (app's);
baseline-r42-before-preflight-20261207T123401Z.* and 164422Z.*; baseline-r42-pre-app-20261207T123651Z.txt, 151745Z,
154246Z and 164702Z; baseline-r42-after-20261207T165829Z.txt; key-check-r42-20261207T123433Z.*, 151801Z.* and 164450Z.*;
main-diff-r42-*.console; post-check-r42-20261207T165828Z.log, post-check-app-facts-20261207T165828Z.json,
post-check-made-since-20261207T165830Z.txt; live-check-w2-20261207T165859Z/.

The lead's folder (/home/claude/cpt-r42-20261205/release/act/r42-act/): item 8's readings (baseline-item8-, cotenants-item8-,
dbline-item8- and swap-item8-20261207T111339Z and 20261207T151630Z), DECLARED_BASELINE.txt, EXPECTED.txt,
DECLARED_BASELINE-w2.txt, EXPECTED-w2.txt, DECLARATION-v2-pre8.md, DECLARATION-v2-before-review.md, DECLARATION-v2.md,
held-check-20261207T084810Z.txt and 150853Z.txt, the CI citations (ci-citation-, ci-merge-final-, ci-pr1567-,
ci-merge2-final-), round-states-20261207T124315Z.txt, the decl_precheck outputs (decl-precheck-v2-151721.txt, decl-precheck-v2b-154232.txt),
decl_precheck.sh, decl_actcheck.py, item8.sh, and the consoles console-*.txt (the first window; console-*-item8-dry*.txt
are item 8's dry runs, 15:17Z to 15:42Z) and console2-*.txt (the second).

The repair and its proofs (/home/claude/cpt-r42-20261205/release/scratch/fix-d759/): the decl_actcheck outputs
(actcheck-v2-151722.txt and actcheck-v2b-154233.txt, 18 of 18 each), before/ and repair.diff, the gate's
live proofs sql-*.sql, the test and mutant runs, findings-r1.txt, findings-r2.txt and findings-decl2.txt, and the lens
folders; the suites scratch/test-work-20261207T130048Z, 133618Z and 141502Z.
