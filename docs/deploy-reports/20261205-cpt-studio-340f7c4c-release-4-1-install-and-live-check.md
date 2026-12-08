# CPT Studio release 4.1 (10120c4399f6 to 340f7c4cadce): the install of 2026-12-05 and the live check

Release 4.1 — the Vascular surgery (vein) and Bariatrics (weight loss) practices, the Excel download of an approved
report, accuracy-41 (the radiology S&I sentence and the official ICD-10-CM text given to the checker), the specialty
check (on), and the CMS reference facts imported and switched on (checker), with billing **off** — was installed on
cpt.quillmd.com and admin.quillmd.com on Saturday 2026-12-05 by the lead (session b2984a7a), under the ruled declaration
`docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md` (sha256 `a953b23e998961ec…`, committed
`e183c6d6` at 18:17:15Z on `docs/cpt-r41-declaration-20261205`, PR #1560 — not merged at the act: D671, below). Every
phase ran through `scripts/run-ruled-mutation.sh` from the detached act checkout
`/opt/meddoc-pro/.worktrees/cpt-r41-act-20261205` at `e183c6d6`.

**The outcome**

- **Installed**, inside the declared window (Saturday 2026-12-05 18:30Z to 21:30Z, 10:30 to 13:30 PST): the window
  opened at 18:51:52Z, the first phase began at 18:52:11Z, app ended exit 0 at 18:57:50Z and the last provisioning at
  18:59:28Z; the install's checks ended with WALK UPLOADS OK at 19:09:05Z.
- **The switch**: blue/green, 9150 → 9151, S1 18:55:07.347Z to S6 18:57:40.460Z (2 min 33 s). App's availability record:
  307 samples every 0.5 s, **every one 200**, both releases seen (`d0b226dd999f0105`, then `ad4e28978a9734a7`); migrate
  one attempt; release 4's web drained in 130.4 s with no connection left; no session ended.
- **The checks**: the post-check (19:05:38Z) exit 0, unexpected differences 0; the live check (19:08:22Z to 19:08:45Z)
  89 of 89; the uploads check WALK UPLOADS OK.
- **The access report** (19:55:41Z, after S3 + 1 h): no 5xx from release 4.1's web in its first hour to any request but
  `/health/`; `/health/` itself 318 requests, 0 5xx.
- Rollback not needed. No billing row anywhere.

**Told, not asked: D458.** The owner was told before the commit in four messages, each the last of its turn, their words
kept byte for byte under `/home/claude/cpt-r41-20261204/decl/`: 14:48:00Z (D666, the item 5 message), 16:23:42Z (D667,
the window moved), and the two corrections of 17:44:19Z (D669) and 18:14:32Z (D670) (Deviations, below). The owner's
only replies, at 16:20:51Z and 16:21:51Z, were questions, answered before the commit; no objection to a told item
(`decl/OWNER-REPLY.md`). After WALK UPLOADS OK the owner was told in one line, at about 19:09Z, that the install's checks were
finished but the first hour's reading, that CPT Studio and the two new owners' sign-ins were the owner's and the members' to use, and that
"Live check document A" may now be answered (D672, D673).

## The revision, the declaration and the citations

- Release: `340f7c4cadce1f7fc7a45cdf750e0db4a6abbab6` (main at D631's revision, PR #1558's merge; first-parent merges
  #1552 to #1558, 140 files, +29,471/−901; `cpt-studio/deploy` byte-identical; the coding path changed in its seven
  named files: `release/act/GATES-r41.md`). Image `cpt-studio:340f7c4cadce` =
  `sha256:6117328d0e2343667c63f3b1879b55e213bab7d9b1bf391f42f69102a729c34e`, replacing release 4's pair (`10120c4399f6`,
  image `sha256:8a763b1870b8…`, web `90bbcb1c74ac…`, worker `7f6ec6f96d9f…`), whose image is kept for the switch-back.
- Migrations `0030_workspace_added_specialties` and `0031_codinground_specialty_check` alone, one nullable column each
  (the image receipt: 26 migrations after 0005, all safe; 0030 and 0031 each "nullable").
- Settings, in app's receipt, the web and the worker: `CPT_STUDIO_ICD10=checker`, `AUTO_ANSWER=off`,
  `ANSWER_EFFORT=high`, `FEATURE_SPECIALTIES=all`, `CMS_FACTS=checker`, `SPECIALTY_CHECK=on`; `CPT_STUDIO_BILLING=off`,
  `CPT_STUDIO_DOCUMENT_PRICE_CENTS=800`; payment mode none; no `CPT_STUDIO_SPECIALTY_CHECK_EFFORT`; coding live, effort
  high.
- The declaration: `e183c6d65a01c0a79afb9aebfaaca9099037ddc8`, committed 2026-12-05T18:17:15Z, 34 min 56 s before the
  first phase; its parent `f4cb93e5` (the swap restore's declaration, D668), then the revision. Every phase's gate block
  reads it tracked, unmodified and committed before the phase began; every receipt's door names it at its full sha256,
  and every receipt's tree reads `e183c6d6`, `descendant-without-runtime-change`.
- The package as run: the eight digests `act_r41.sh` compares are printed, identical, in all twelve act logs, and the
  twelve window scripts of "The package as run" hash today to their declared digests.
- Citations. The revision's push runs, read at 08:04:31Z by full SHA and by branch, both views identical: CI
  `47282549228`, cpt-studio `47282548997`, secrets-scan `47282549117`, each completed/success (GATES-r41.md). The
  declaration's PR #1560: its CI run `47552818670` failed in "Fresh application tests" at the job's last step alone
  (`pip_audit -r rebuild/requirements.txt`: 30 advisories against the QuillMD rebuild's filelock 4.2.1, published after
  the revision's own CI passed) — so there is no merge commit, and no merge-commit citation was read (D671; Deviations).

## Measured before the declaration

- **The rehearsal** (`rehearsal-2`, 08:21:58Z to 08:26:03Z, exit 0): REHEARSAL PASS — files 1, forward 4, provision 3,
  specialty 7, back 6 (X4 among them) and again 4 gates passed, 0 failed; every load sample 200 (m 12, s 89, b 105,
  f 128); `RESULT.md` sha256 `85445738ec52ad99…`. The first run (08:11:47Z to 08:15:33Z) ended REHEARSAL STOP on two
  causes of the rehearsal's own shape, fixed (D660); nothing was taken from it.
- **The gates on the revision**: D618's final full suite on `7625cbfd0` (its tree the revision's, `83d1086c`), 4,781
  tests in 133 logs, every log OK; the browser walk 176 of 176 (the CI floor 171); the CI script's checks 20 of 20.
- **The package**: 16 of 16 tests, 1,230 of 1,230 checks (D664's run, summary `e43174a9e402abbf`); six review rounds,
  the last with no behavioural HIGH or MEDIUM left (D657).
- **Held declarations**: `held_check_r41.sh` exit 0 — three READ IT, none POSSIBLY HELD, each judged not held in the
  declaration (`release/act/held-check-20261205T081356Z.log`). **The walk's practice**: WALK DOCUMENT OK for gi-01
  (`6c450473-ceb7-4f06-8660-d5794a3cb777`).
- **The paid checks**: every pair of the order passed (its eight). Two other pairs ran and failed, each judged — never
  the class rule — and replaced in the order by a NEW pair that passed: acc41-s-and-i (L1, kind: check, D662;
  acc41-s-and-i-2 passed in L2) and acc41-controls-1 (L2, kind: document, D664; acc41-controls-1-2 passed in L3) (The
  paid checks' ledgers, below).
- **The declaration itself**, refuted by a workflow before the commit: 19 findings confirmed, three MEDIUM and none
  HIGH, all repaired (D669); a recheck found one MEDIUM and ten LOW, all repaired (D670).

## Before the first phase

The window opened at 18:51:52Z (D672). The health check, report-only
(`/opt/meddoc-pro/docs/preflight-reports/preflight-20261205T185152Z.md`, untracked): yellow on disk (83% used) with the
host's swap full (4,095 of 4,095 MB), no stop, as at release 4's act; no `cptg-*` test copy and no `cpt-r41-rh-*`
container; the co-tenants green by the act checkout's `scripts/check-cotenants.sh` (sha256 `3bc5bf03…`). Release 4.1's
QUIET-HOLD set and both suite slots free (D672). The last inert listing before the window (18:18Z to 18:49Z) printed
nothing (`release/act/inert-listing-20261205T181810Z.txt`, empty).

`baseline_diff_r41.sh`, at once before the preflight: **BASELINE PASS** under this declaration
(`release/act/baseline-r41-before-preflight-20261205T185201Z.verdict`, written 18:52:03Z, on the reading of 18:52:02Z).
That reading differs from the declared baseline in `read_at`, the last audit's age and the web's connection ages alone;
the database container's line is the declared one (`1c5498b3aacc…`, started 2026-11-26T06:48:03.550463829Z) and its
swap limit reads 0.

## The act, phase by phase (UTC, the act logs' own times)

Receipts are under `/home/claude/cpt-studio-install-20261023/`; logs and consoles under
`/home/claude/cpt-r41-20261204/release/act/`.

| phase | start | end | exit | receipt | its summary |
|---|---|---|---|---|---|
| preflight | 18:52:11 | 18:52:22 | 0 | `preflight-20261205T185218546181Z.json` | baseline recorded; no blocking problem |
| image | 18:52:30 | 18:52:56 | 0 | `image-20261205T185254935201Z.json` | built `cpt-studio:340f7c4cadce` = `sha256:6117328d0e23` |
| converter | 18:53:03 | 18:53:14 | 0 | `converter-20261205T185312522476Z.json` | the converter running `sha256:6117328d0e23` with no network (replaced) |
| icd10cm-tables | 18:53:23 | 18:53:29 | 0 | `icd10cm-tables-20261205T185325598887Z.json` | 3 ICD-10-CM Table-and-Index archives in the files volume |
| cms-facts | 18:53:36 | 18:54:17 | 0 | `cms-facts-20261205T185411691194Z.json` | 8 CMS facts files imported or already loaded |
| preflight (TAG `preapp1`) | 18:54:27 | 18:54:38 | 0 | `preflight-20261205T185433076472Z.json` | baseline recorded; no blocking problem |
| `pre_app_r41.sh` (`preapp1`) | 18:54:38 | 18:54:42 (its log's write time) | **PRE-APP PASS** | `pre-app-r41-340f7c4cadce-preapp1.log` | pending exactly 0030 and 0031; 251 rows exact, the 9 declared rows each at its value |
| app | 18:54:54 | 18:57:50 | 0 | `app-20261205T185744468247Z.json` | S1 18:55:07.347, S2 18:55:10.889, S3 18:55:13.487 (the vhost switched 18:55:14.490), S4 18:55:17.701, S5 18:55:27.369, S6 18:57:40.460; 9150 → 9151; 307 samples, 0 not 200; migrate one attempt; 227 encounters, 138 coded, 0 unknown, 0 holds; states recomputed, none changed; billing off; 1 item for the owner (below) |
| passages | 18:58:11 | 18:58:27 | 0 | `passages-20261205T185822936431Z.json` | 3 files already loaded (4, 16 and 42 passages), nothing changed |
| license-note | 18:58:33 | 18:58:44 | 0 | `license-note-20261205T185839529050Z.json` | no reference source holds the old note; nothing changed |
| verify | 18:58:45 | 18:58:56 | 0 | `verify-20261205T185851998644Z.json` | 340f7c4cadce verified; co-tenants and app.quillmd.com unchanged; billing off; the TLS policy's 2 findings (D27) |
| provision-vascular-surgery-vein | 18:59:05 | 18:59:16 | 0 | `provision-20261205T185912501377Z.json` | owner-vein and review-agent-vein created |
| provision-bariatrics-weight-loss | 18:59:17 | 18:59:28 | 0 | `provision-20261205T185924440382Z.json` | owner-bariatrics and review-agent-bariatrics created |

`pre_app_r41.sh` logs its start (18:54:38Z) and its reading (`read_at` 18:54:40Z), never an end. Its row's end,
18:54:42, is the write time of its log and its byte-identical console (18:54:42.787Z), the time D672 records for
PRE-APP PASS: the only time in this table that no log line carries.

Each phase's console (`console-*.txt`) was written at the phase's end, before the next phase began, and ends with its
log's exit 0. Passages' log records app's availability record read first: every sample 200 (307, `non_200_count` 0), so
no judgment was needed; `release/reasons/` holds no file. No phase ran twice. No billing-grant ran (billing off).

## Each declared row against what was read

### Expected changes, per phase

| declared | read | |
|---|---|---|
| preflight, image, converter, preflight again: no row of the database | before app only the nine declared cms-facts rows moved, besides the clock rows (the declared baseline against the pre-app reading) | as declared |
| image builds `cpt-studio:340f7c4cadce` | `sha256:6117328d0e23…`, 649,384,840 bytes; 26 migrations after 0005, all safe | as declared |
| converter replaces release 4's converter | replaced; verify: healthy, running, the revision's image | as declared |
| icd10cm-tables: the three pinned archives copied as `reference/<sha256>.zip` (a copy already there left as it is), no row | three named — FY2026-October `abfc45a5…`, FY2026-April `c623e471…`, FY2027 `37baa476…` — each `copied: true` (none was there before) | as declared |
| cms-facts: eight files; seven new copies, about 11 MB; 2026-Q4 already loaded; seven imported | seven `loaded` and copied (11,277,138 bytes; each receipt sha256 equal to its source file in `/home/claude/cpt-r32-20261201/ref/downloads/`); 2026-Q4 "already loaded … nothing changed", not copied | as declared |
| `baseline_diff_r41.sh` before cms-facts only; a BASELINE PASS at most 900 s before image and before cms-facts | PASS at 18:52:03Z; image 27 s after it, cms-facts 93 s after it; cms-facts ran once | as declared |
| `pre_app_r41.sh`: PRE-APP PASS; pending exactly 0030 and 0031; the cms-facts rows as declared; release 4's pair serving on 127.0.0.1:9150; quillmd-cpt STAGE_9150 and both stages the revision's renders; the declared database container; no test copy | all of it: 44 migrations applied, 46 on disk, the two pending; 251 rows exact, the 35 coding rows unmoved, the 9 declared rows each at its value; web and worker `10120c4399f6`, the web on 9150; STAGE_9150 `3532f50c8f74`, STAGE_9151 `57e1bec0fd22`; `1c5498b3aacc`, no restart; no `cptg-*` (the script stops on one) | as declared |
| app: migrate applies 0030 and 0031 alone (one attempt) | `app-20261205T185454936726Z-01-migrate.log`: attempt 1, exit 0, the two migrations and nothing else | as declared |
| the web switched 9150 to 9151 (S1 to S6), the worker replaced (S4) | the vhost `3532f50c8f74` → `57e1bec0fd22`; the web started at S1, the worker at S4, neither restarted, `oom_kill` 0 (post-check) | as declared |
| every container with the six settings, `CPT_STUDIO_BILLING=off`, `CPT_STUDIO_DOCUMENT_PRICE_CENTS=800` | app's receipt, the web and the worker each name them; no payment key or payment file | as declared |
| app's clinical counts equal the reading it ran on | 227 encounters, 138 coded; jobs and runs by kind and state; 0 unknown outcomes, 0 sends in flight, 0 holds; the coding build's four tables 26, 21, 157 and 16 (220) | as declared |
| its receipt names release 4's pair as replaced | web and worker `10120c4399f6`, image `8a763b1870b8…` | as declared |
| passages, license-note, verify as release 4; license-note changes no row | passages: nothing changed; license-note: 9 sources, none holding the old note, 0 updated; verify ok | as declared |
| provision vein, then bariatrics, after license-note and the newest verify, each once: category, workspace, owner, agent, memberships, one `account.provisioned` per account; both accounts `created`, `reset_passwords` false | vein at 18:59:05Z, bariatrics at 18:59:17Z, each after verify (ended 18:58:56Z), each once; `created`, `created`; `reset_passwords` false; `require_password_change` true; the rows below | as declared |
| billing-grant: none | none (the post-check: no billing-grant receipt) | as declared |

### Database deltas before app (cms-facts)

All nine rows, each to its declared value (`pre_app_r41.sh`'s comparison with the declared deltas, both directions):
`reference_sources` 2 → 9; `reference_facts` 34,665 → 81,516 (+46,851: the seven import logs' own counts, 15,060,
15,095, 15,162, 383, 383, 384 and 384); the seven `reference_source` rows — the MUE tables 2026-Q1, Q2 and Q3 (note md5
`40a09bcd…`) and the HCPCS modifiers of January, April, July and October 2026 (note md5 `4d948154…`). No other row moved
but `read_at`, the last audit's age and the web's connection ages, all set aside.

### Database deltas against the reading app ran on (the post-check)

Every row of the declaration's table moved as declared (`release/act/expected-r41.txt`, 32 rows, made by the
post-check's own reader): `studio_migrations` 29 → 31, the last `0031_codinground_specialty_check`; the two columns
absent → present, each with 0 values set; `categories` and `workspaces` 3 → 5; `users` and `table_rows studio_user`
12 → 16; `memberships` 10 → 14; `audit_event account.provisioned` 7 → 11; the two categories (`fable-coding@1`), the two
workspaces, the four members and the four accounts present; the four passwords usable, the two owners flagged to choose
their own at the first sign-in and the two agents not. `audit_events` 2,855 → 2,859, by its declared parts alone (four
`account.provisioned`). **Unexpected differences: 0**; nothing subtracted.

### Rows that moved without a declared delta (all set aside, named)

Between the pre-app reading (18:54:40Z) and the post-check's (19:05:39Z): `login_attempts` 213 → 214;
`studio_accessrecord` 724 → 725 (`r1_table` and `table_rows`); `studio_ratewindow` 0 → 3; `last_audit` (now
`account.provisioned` at 18:59:23Z); `web_db_connection_ages` (the new web's four connections). Each is one of the
comparison's set-aside rows (`baseline_compare_r41.py`'s `SET_ASIDE_FIRST` and `SET_ASIDE_PAIRS`, release 4's word for
word). The one sign-in and the one access record fit the scan (18:59:38Z, as review-agent; the post-check's record
equation since S4 reads `list 1=1`). `password_hashes_digest` moved (`34c90021…` → `1099bd90…`); it is set aside in the
post-check alone, as declared, and judged instead: `r41_password_others` reads `34c90021…` before app and after.

### Clinical counts

Identical. App's counts equal the reading it ran on; at the post-check every clinical row equals that reading, and no
document was made since it (`release/act/post-check-made-since-20261205T190540Z.txt`: 0). The live check's two uploads
came after and are judged by the uploads check alone (below): exactly those two, both in the vein practice by its
review agent, the stop document stopped before coding and the walk's document coded, no billing row.

### Must not change

| declared | read | |
|---|---|---|
| every clinical row until the live check's two uploads | post-check comparison exit 0, unexpected 0, documents made since 0 | held |
| the existing accounts, memberships and workspaces | every existing `account`, `member` and `workspace` row of the post-check's reading unchanged | held |
| password hashes (`r41_password_others`) | `34c90021…` before app and after | held |
| operator grants | `ops-agent` ended, `platform-operator` standing, unchanged; ops-agent holds no standing grant | held |
| release 3's ICD-10-CM releases and codes | `studio_diagnosisrelease` 3, `studio_diagnosiscode` 294,775, unchanged | held |
| release 4's five billing tables, 0 rows each | 0 each at the post-check and again at the uploads check (19:09:05Z) | held |
| the database container and its limits | `1c5498b3aacc…`, its start unchanged (no restart); `memory.swap.max` 0 and `memory.max` 536,870,912 (the post-check's reading and verify) | held |
| `/etc/cpt-studio/` beyond the two owners' initial-credentials files | the provisioning receipts name exactly those two files and the post-check holds each receipt to its path; **no kept check lists the folder's other entries after the act**, and this report opens nothing there | not read whole (named) |
| the co-tenants' answers and app.quillmd.com | verify: unchanged; post-check: co-tenants exit 0, app.quillmd.com still served QuillMD's certificate | held |
| every other nginx vhost | verify compares sites-available, sites-enabled, `nginx.conf` and `conf.d` with the preflight's reading plus quillmd-cpt: ok | held |
| `deploy/` byte-identical | the revision's `cpt-studio/deploy` equals release 4's (GATES-r41.md: exit 0) | held |
| every image (release 4's `cpt-studio:10120c4399f6` kept) | post-check: release 4's `8a763b1870b8` kept with its revision, the revision's `6117328d0e23` another; the preflight receipts (before app) read only two pinned images present, `postgres:17.11-alpine@sha256:18cfe3ef…` and `sha256:9b84b0c7…`; **no kept check lists the host's other images before or after the act** | release 4's image held; the rest not read whole (named) |

### Validation per phase

Every receipt `ok: true`, named in its act log and its console; the post-check's phases check (exit 0) holds their
order — icd10cm-tables and cms-facts before app; passages, license-note and verify after it, in that order; both
provisionings after verify, vein first. PRE-APP PASS before app (app began 12 s after the pre-app log's last write; the preflight under the same
TAG ended seconds before the pre-app reading). Verify ok, billing off in one mode in the web and the worker. The
post-check exit 0, every part 0. The live check 89 of 89. WALK UPLOADS OK. The access report after S3 + 1 h, clean.

### Stop conditions

| declared | read | |
|---|---|---|
| any refusal of `act_r41.sh` | none: twelve calls, one per phase, each exit 0; each ran as `act_r41.sh <phase> > act/console-<phase>….txt 2>&1`, so its stderr, where `refuse()` alone writes (`act_r41.sh` line 132; a refused call makes no act log), is in its console; the twelve consoles each end `log act-r41-<phase>.log (exit 0)` and none holds a line beginning `act_r41.sh: `; no `attempt` or `decl-` log; `release/reasons/` holds no file | not met |
| PRE-APP STOP | PRE-APP PASS (`pre-app-r41-340f7c4cadce-preapp1.log`) | not met |
| a non-200 sample in app's availability record, S1 to the end of S5 | 307 samples, `non_200_count` 0; passages ran with no decision file | not met |
| a post-check UNEXPECTED (a member's own use included) | `post-check exit 0`, unexpected differences 0 | not met |
| a vein walk that did not pass | pass, run once | not met |
| a live check or walk check STOP (the four-Excel-checks case included) | 89 of 89, the Excel download's four checks among them; WALK UPLOADS OK | not met |
| a 5xx of the new web in its first hour | 0 on cpt and admin; `/health/` 0 | not met |
| a post-check naming app's availability record judged before passages | no record was judged: every sample 200 | not applicable |
| the act ending without 11.8's line | 11.8's line sent at about 19:09Z (D673) | not met |
| the owner objecting | no objection to a told item (`decl/OWNER-REPLY.md`) | not met |
| before the commit: the suite, the browser gate, the citation, a paid pair failed on the class rule, the rehearsal | as "Measured before the declaration" reads; no class-rule judgment | not met |
| the preflight health check: a QuillMD container unhealthy, or a host answering 502/503/504 | yellow on disk and swap alone, no stop | not met |
| the installer's preflight or verify refusing a uid 10150 task | none: no `cptg-*` before the window or at pre-app; both preflight receipts (`preflight-20261205T185218546181Z.json`, `preflight-20261205T185433076472Z.json`) and the verify receipt (`verify-20261205T185851998644Z.json`) `ok: true`; each phase exit 0; no TAG but `preapp1` | not met |
| the window's end | every phase began inside the window (app at 18:54:54Z; the last provisioning ended 18:59:28Z) | not met |

### Read, and not in the declaration (named)

- **App's "1 item for the owner"**: its install-counts report line — the Fable coding build's tables already hold rows
  (CodeDecision 26, CodingAnswer 21, CodingRound 157, ExportArtifact 16), which the installer expects only on a
  reinstall. Release 3.2's and release 4's app receipts carry this line too, each with its own counts: release 3.2's
  (`app-20261202T141651820593Z.json`) CodeDecision 20, CodingRound 16, ExportArtifact 15 (its CodingAnswer 0 left out
  of the line), release 4's (`app-20261202T225234961028Z.json`) CodeDecision 20, CodingAnswer 21, CodingRound 156,
  ExportArtifact 15; this act's counts are the declared baseline's. Not a finding.
- **Verify's TLS policy**: two findings (TLSv1.3 with ChaCha20 negotiated on cpt and admin, outside the policy) — D27's
  two standing findings, as at releases 3.2 and 4.
- **Verify's database cgroup**: `memory.swap.current` 78,372,864 and `memory.swap.peak` 112,332,800 bytes, against
  release 4's verify of 2026-12-02 (6,537,216 and 9,089,024) — consistent with pages the database swapped out while its
  limit read `max`, before D668's restore; `memory.swap.max` 0 holds and lets no more out. Not a declared row.
- **The scan's two soft warnings** (`encounters.scanned`: the scan opens no document, by design; `scan.json.wording`: a
  provider word in `/api/session`'s `diagnosis_acknowledgement`) — the same two release 4's scan carried
  (`/home/claude/cpt-r4-20261130/release/act/scan-20261202/scan-evidence.json`).
- **`nginx -t`**: syntax ok, with two co-tenant vhosts' protocol-option warnings and quillmd.com's conflicting server
  names — identical in both preflights and in app.
- **The post-check's co-tenant lines**: its log shows two hosts because it prints the co-tenant check's last three lines
  (`tail -3`); its verdict is the check's exit code, 0.

## The scan, the post-check, the vein walk, the live check and the uploads check (11.6 to 11.8)

- **The scan** (18:59:38Z to 18:59:39Z; `ops/scan_customer.py` from the act checkout with the GI agent's flat
  credentials, no bytecode written): "customer scan of https://cpt.quillmd.com as review-agent: pass" — 17 requests, GET
  only beyond the sign-in and out, no document opened; 17 checks, 15 pass and the two soft warnings above. Begun 524 s
  before the live check (its limit 7,200 s).
- **The post-check** (19:05:38Z to 19:05:44Z; after S1 + 600 s (19:05:07Z), S4 + 600 s (19:05:18Z) and the scan):
  **exit 0** — comparison, health, co-tenants, ingress, release-1 controls, release-2 reads, feature settings, billing
  off, counts, record equation and phases each 0. Health ok, serving the revision (`ad4e28978a9734a7`); quillmd-cpt the
  revision's stage for 9151 (`57e1bec0fd22`); the quillmd vhost its pinned after state (`b3ab66023547`); both CPT hosts
  served the cpt-studio certificate; the converter the revision's image, no network, healthy, read-only; the database
  container as declared; 0031 the last migration and every index valid (release 3's 22, release 4's 23); release 4.1's
  two columns present and empty; the four new accounts as declared and every other hash unchanged; the web one master
  and four workers, none started after S3; no security event since the Baseline reading, none of the scheduled
  maintenance's either; no billing account or row; 366 nginx access lines since the act began, none buffered to a file.
- **The vein walk** (19:06:25.282Z to 19:07:55.061Z; `ops/walk.cjs --allow-live-provider --hold-answers` as
  review-agent-vein in "Vascular surgery (vein)"): its folder was made only after `walk_paid_r41.py` and the
  post-check's last line passed (the command's `&&` chain; WALK PAID OK on L1's vn-11 is D672's record, the gate's console not kept). One document, `doc-1.txt`
  (1,853 bytes, sha256 `469bc59e…`, equal to L1's vn-11 and to `live_check_r41.py`'s pinned `VEIN_WALK_SHA256`), id
  `163c7c81-2b0c-4e0a-a26f-02fad0f97e00`: **pass** — 94 checks, 87 pass, 5 skip (answers held; no bundle or file scan),
  2 soft warn (wording); coded in one round (19:07:43Z); its line and its diagnosis approved; the draft PDF, the
  approved PDF and the approved **Excel** downloaded (each 201, the same bytes on a second fetch); then both approvals
  undone (the undo checks pass). Run checks: 10 pass, 1 skip (`billing.funded`: billing off), 1 soft warn
  (`scan.session.wording`).
- **The live check** (19:08:22Z to 19:08:45Z; `live_check_r41.py --billing off`): **89 of 89** — the scan's and the
  walk's evidence (vn-11 by sha256, one round, begun after the post-check passed); both hosts' health and release
  digest; the CSRF and session cookies on cpt's sign-in, HSTS on both hosts' `/health/` answers, and the AMA line on both
  sign-in pages and in cpt's page shell; the hashed, immutable static
  files and the console's fonts; the documents, queue and recent lists in release 2's shape; release 4's client
  (`customer-2026-11-30`) answered 409 `client_outdated` on a list and on the search; billing's routes 404 with billing
  off; `/ops/` 404 to a member; the vein and bariatrics agents signing in (each session naming its practice and
  specialty, a reviewer, billing null); the stop document `fc7e09e6-e8ca-4180-8cfa-1fcf7699b861` uploaded to the vein
  practice (201) and stopped before coding after 20 s — `other_specialty`, one round, no code row — its sentence naming
  Gastroenterology, nothing coded or charged; the agent's "Don't code it" refused 409 (TOLD 6), the document still
  `other_specialty`; nothing charged; the walk's document coded; the Excel download's four checks. Its 52 kept answers:
  200 ×32, 302 ×8, 404 ×7, 409 ×3, 401 ×1, 201 ×1. One cosmetic flaw (The limits met).
- **The uploads check** (`walk_check_r41.sh uploads`, its console written at 19:09:05Z): **WALK UPLOADS OK** — exactly
  the two documents made since the post-check (two, none other), both in the vein practice by review-agent-vein: the
  stop document one round, failed, kind specialty, outcome other (Gastroenterology), the check's two reads alone (no
  referee, no coder run), state `other_specialty`; the walk's document passed by the check's two reads and coded by the
  coder's two sends, state `ready`; release 4's five billing tables 0 rows each.
- **The live check's cost** is not read into a kept file. Its sends were the stop document's two check reads and the
  walk's document's two check reads and two coder sends; the declared estimate was about $0.76 (vn-11's own L1 entry,
  $0.6309, and or-03's two reads, $0.1320).

## The first hour (11.9)

Release 4.1's QUIET-HOLD lifted at 19:55:40Z (D673). `access_report_r41.sh act` at 19:55:41Z (S3 + 1 h = 19:55:13Z):
in release 4.1's first hour (18:55:13Z to 19:55:13Z), cpt 518 requests (2xx 438, 3xx 9, 4xx 71, **5xx 0**) and admin
53 (**5xx 0**); 5xx to any request but `/health/`: **0**; `/health/` 318 requests, 0 5xx (so none after the availability
record's end, 18:57:40Z, either). The hour before S1 (context only, never judged): cpt 4 requests, admin 16, 5xx 0.
Of the two release 4.1 routes the declaration names, `POST /api/encounters/{id}/not-coded` printed as its template
(1 request); the specialties route (`/ops/workspaces/{id}/specialties`, the console's act on a practice's
specialties) had no request in the hour, so its printing as its template was not seen on live (named): the reader's
route words hold `specialties` (`access_report_r41.sh` line 196, equal to the revision's `ROUTE_WORDS`;
`tests/t_log_readers_r41.py`).

## The paid checks' ledgers

On a test copy of the revision (`cptg-*` on 127.0.0.1:9940), one pair at a time, effort high, in three ledgers under
`/home/claude/cpt-r41-20261204/release/act/paid-r41/` (L1 10:13:26Z to 10:33:06Z, L2 12:51:10Z to 12:58:02Z, L3
14:41:20Z to 14:45:23Z). Each document's state is the one its pair ended on.

| ledger | pair | verdict | known cost | documents (id: state) |
|---|---|---|---|---|
| L1 | vein | PASS | $1.4385 | vn-11: ready; vn-05: ready |
| L1 | bariatrics | PASS | $1.5697 | ba-07: ready; ba-05: ready |
| L1 | specialty | PASS | $0.8710 | gi-05: ready; or-03 (in the GI practice): other_specialty, no coder run |
| L1 | specialty-2 | PASS | $0.2291 | vn-04 (in the bariatrics practice): other_specialty; knee-injected (GI): other_specialty |
| L1 | specialty-3 | PASS | $1.0581 | two-notes (GI): other_specialty; scanned-gi: ready |
| L1 | acc41-s-and-i | **FAIL** | $2.2462 | GI-227: needs_review, passed; GI-208: awaiting_answer, failed on its expectation alone |
| L2 | acc41-s-and-i-2 (NEW, in its place) | PASS | $1.9477 | GI-206: ready; GI-209: needs_review |
| L2 | acc41-controls-1 | **FAIL** | $0.3764 | GI-210 (GI): other_specialty, outcome unsure after three reads, never coded; GI-218 not sent |
| L3 | acc41-controls-1-2 (NEW, in its place) | PASS | $0.8705 | GI-218: ready |
| L3 | acc41-controls-2 | PASS | $0.6902 | NEU-225: needs_review |

- **The first failure**, acc41-s-and-i: `L1/JUDGMENT.md` **kind: check** — the paid check's own expectation compared
  every line of the control's first round, while class 3 decides one thing; the control's radiology line stood ready as
  recorded (D662). L1 closed; the NEW pair **acc41-s-and-i-2** went on in its place in L2 and passed.
- **The second failure**, acc41-controls-1: `L2/JUDGMENT.md` **kind: document** — the specialty check could not tell
  whether GI-210 is the GI practice's work and stopped it for a person, as TOLD 4 says (D664). L2 closed; the NEW pair
  **acc41-controls-1-2** (GI-218 alone) went on in its place in L3 and passed. GI-210 was never sent again and nothing
  replaced it.
- **The programme**: **$11.2976** known across every ledger (L3's last line, `programme_known_usd` 11.297576), 0 runs of
  unknown cost, no killed run, no class-rule judgment. The specialty check cost $0.0652 to $0.3764 and 5.5 s to 54.3 s
  of reads a document (17 documents), never above TOLD 10 (`told10_above` empty in every entry). The walk kept vn-11,
  its own entry passed.

## Deviations from the runbook

1. **D667 — the window moved earlier at the owner's request, and the daily maintenance fell inside it.** The item 5
   message (14:48:00Z, D666) told a window of 21:30Z to 01:00Z, placed away from the daily maintenance, with the
   stay-off from 19:45Z. At the owner's question of 16:21:51Z, asking to install now (no objection), the lead moved it: stay off
   from 16:30Z (08:30 PST), the window Saturday 18:30Z to 21:30Z (10:30 to 13:30 PST), told at 16:23:42Z. The reasons
   for 21:30Z had been time to read and object (the owner had read it) and distance from the maintenance. The deviation, which
   the declaration records: the next daily maintenance, due about 19:08Z, fell inside the window. D669 corrected D667's
   reasoning: the daily maintenance is no job — it writes no job, no provider run and no audit event, so it can make no
   BASELINE WAIT, and every row it moves is a set-aside one. Read: it had not run at the post-check's reading
   (19:05:39Z, `last_maintenance_daily` 2026-12-04T19:07:48Z); the post-check names no security event of the schedule;
   no kept reading after 19:05:39Z names it, and nothing judged after the post-check reads a row it writes. Item 8's
   reading (17:48:23Z) came after the stay-off began; item 8's first read (16:29:48Z, deviation 2) came 12 s before
   it — the database container's two cgroup files and its `docker inspect` line, read-only, no row read, nothing a
   member's use could move; the first full reading (`readings/pre-swap-reading-20261205T163042Z.txt`, 16:30:42Z)
   came after it.
2. **D668 — the database's swap limit restored under its own ruled act.** At item 8's first read (16:29:48Z) the
   database's `memory.swap.max` read `max` (`memory.max` 536870912; the container not restarted — the pattern the
   runbook's "The swap limit" describes). It was restored before the baseline under its own declaration,
   `docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md` (sha256 `dd201a4312cdede5…`, committed
   `f4cb93e5` at 16:31:28Z on `docs/cpt-studio-db-swap-restore-20261205`, now the parent of this act's declaration):
   through the door 16:31:50Z to 16:31:57Z, exit 0 (D668's record; the door's console not kept), `docker update --memory 512m --memory-swap 512m cpt-studio-db`, no
   restart. The readings (`release/act/readings/`): `pre-swap-reading-20261205T163042Z.txt` and
   `pre-swap-recheck-20261205T163145Z.txt` read `max`, `post-swap-reading-20261205T163205Z.txt` reads 0, encounters 227
   and no job in each. This is the runbook's own path; it is listed because it is a second ruled act on the day, under a
   declaration of its own, which reaches main in PR #1560 beside this one.
3. **D671 — the act ran from the declaration's branch commit, not a merge commit.** The runbook's item 9 merges the
   declaration through `scripts/merge-pr.sh` and reads the merge commit's runs to completion before `pre_app_r41.sh`, and
   item 10 makes the act checkout at that merge commit. PR #1560's required "Fresh application tests" failed at its last
   step alone — `pip_audit -r rebuild/requirements.txt`: 30 advisories against filelock 4.2.1 in the QuillMD rebuild's
   requirements, published on 2026-12-05 after the revision's own CI passed, fixed in 4.3.0 — while every test suite of
   the job passed (the lead's copy of the job's log, `/home/claude/cpt-r41-20261204/release/act/pr1560-fresh-tests-47552818670.log`,
   sha256 `fc4aaea136ea4180…` — GitHub's raw log of run `47552818670`'s job `145776140472`, which can be fetched
   again and compared while GitHub keeps it: "Found 30 known vulnerabilities in 1 package" at 18:49:19Z, exit code 1; the suites
   before it 20, 3,853, 211 and 1,761 tests, each OK); unrelated to CPT Studio and to the docs-only PR, it blocks every
   merge to main. The lead decided
   (18:51:27Z): the act checkout detached at `e183c6d6` (the declaration's commit, pushed; its parent the swap restore,
   then the revision), `act_r41.sh`'s own binding holding at every phase (detached, clean, the revision an ancestor,
   `cpt-studio/` and the door unchanged from it, the declaration tracked and unmodified); nothing reaching main outside a
   PR; precedent D524 (release 3.2's continuation declaration on a branch, merged after its act); MAIN_DIFF read at the
   act's start and before app instead of on a merge commit; PR #1560 to merge after the act, with this report. Read for
   this report: every receipt's tree is `e183c6d6`, `descendant-without-runtime-change`; the act checkout is clean today;
   the door's gate held at every phase. MAIN_DIFF was read with a fetch twice, each in
   the runbook's form (fetch, then the diff on the four paths): #1 at 18:17:14Z in
   `/opt/meddoc-pro/.worktrees/cpt-r41-swap-20261205`, before the commit (D670), and at the act's start, 18:51:27Z, in
   `/opt/meddoc-pro/.worktrees/cpt-spec-20261203`, in the command that made the act checkout, 25 s before the window
   opened. Neither reading's console is kept in a file, and each printed `$?` after a `$(date …)` in the same `echo`,
   so its printed 0 was date's status whatever the diff returned (Notes for the next release). What is kept is each
   fetch's record, its worktree's `FETCH_HEAD`, read for this report:
   `/opt/meddoc-pro/.git/worktrees/cpt-r41-swap-20261205/FETCH_HEAD` (written 18:17:14.906Z) and
   `/opt/meddoc-pro/.git/worktrees/cpt-spec-20261203/FETCH_HEAD` (18:51:27.691Z), both 102 bytes, sha256
   `5b5a5e5877a54ce3…`, each naming main as `340f7c4cadce`, the revision itself — so main held nothing beyond the
   revision at either time. Both were read by the lead at 21:56:02Z; the swap worktree's was then overwritten at
   21:59:35Z by the lead's own fetch of the declaration branch for this report's commit, so that reading is now its
   only record; the other is kept with its time as `release/act/readings/fetch-head-cpt-spec-20261205T185127Z.txt`. **The reading D671 planned
   before app was not taken**: no `FETCH_HEAD` on the host was written after 18:51:27.691Z, and none of the lead's
   commands from the window's opening (18:51:52Z) to app (18:54:54Z) read main, so main went unread for the 3 min
   26 s before app. The act checkout differs from the revision by nothing on MAIN_DIFF's paths (`cpt-studio`,
   `scripts/run-ruled-mutation.sh`, `scripts/lib`, `scripts/check-cotenants.sh`).
4. **The package changed after review round 6 (D657)**, each change recorded in PACKAGE-NOTES.md and judged by the lead,
   none of them a window script:
   - **D658**: `rehearsal_r41.sh` and `tests/t_rehearsal_r41.py` — the again step's release 4.1 worker replays from an
     empty folder (with the coder disabled, the Retry round fails before the specialty gate's backstop, so the again gate
     would have stopped a correct install).
   - **D660**: `rehearsal_harness_r41.py` and `rehearsal_r41.sh` — wait_web and recompute, copies of the installer's S1
     wait and S6 recompute, after the first rehearsal's REHEARSAL STOP.
   - **D661**: `paid_pairs_r41.json` — the five controls' lines filled from D525's recorded run.
   - **D662**: `paid_checks_r41.py`, `paid_pairs_r41.json`, `tests/t_paid_checks_r41.py` — the controls held to class
     3's measure, after three independent refutation lenses (the third, D663, found no verdict defect and changed
     nothing); the NEW pair acc41-s-and-i-2.
   - **D664**: `paid_pairs_r41.json`, `paid_checks_r41.py`, `tests/t_paid_checks_r41.py`, `tests/t_docs_r41.py` — the
     NEW pair acc41-controls-1-2, the runner's shape check of recorded lines before any send, the LINES count by D661's
     five.

   After each change the package tests ran again (the last: 16 of 16, 1,230 of 1,230) and every older copy of a package
   script was made inert (its listings empty at 09:42Z, 12:21Z, 14:12Z, 17:01Z and 18:18Z). The twelve window scripts
   hash today to "The package as run"'s digests, and the eight `act_r41.sh` compares are printed, identical, in every
   act log.
5. **The told corrections of 17:44:19Z (D669) and 18:14:32Z (D670).** Message (1), 14:48:00Z, said GI-210 had been
   replaced by another control; it was not — acc41-controls-1-2 is GI-218 alone — and message (2), 16:23:42Z, gave the
   moved window as three approximate times, without its weekday, date or end. The declaration's review (D669) found
   both, and that each pair's known cost had been told for two pairs only. Message (3), 17:44:19Z
   (`decl/CORRECTION-as-sent-20261205T174419Z.md`, 2,250 bytes, sha256 `9495b501…`): the window as declared, in UTC and
   Pacific with its weekday and date, about 100 minutes, and what happens at its end; the switch a little after 19:00Z;
   that nothing replaced GI-210 and what class 3 was shown to do; every pair's verdict and known cost; the swap restore.
   Its recheck (D670) found message (3) wrong on one point: it named GI-210 as the case the accuracy work was most unsure
   about, while accuracy-41's named residual is described on GI-208, which L1 measured and held (its radiology line
   ready as recorded). Message (4), 18:14:32Z (`decl/RESIDUAL-CORRECTION-as-sent-20261205T181432Z.md`, 707 bytes, sha256
   `aadc90ea…`): that correct reading — only GI-208's second control, GI-210, unmeasured — and the switch around 19:30Z,
   finished by about 21:00Z. Both before the commit (18:17:15Z); no reply from the owner after 16:21:51Z.
6. **Named beside them, no runbook item: the switch came earlier than told.** Message (3) told the switch a little after
   19:00Z and message (4) around 19:30Z (11:30 PST), finished by about 21:00Z; the vhost switched at 18:55:14Z and the
   checks finished at 19:09:05Z. It was inside the declared window, with the owner and every member under the stay-off
   from 16:30Z until the owner was told at about 19:09Z; it is named because it is not what the owner was told.

## The limits met

- **The live check's one cosmetic flaw**: its stop-sentence check ("its sentence: stopped before coding, naming
  Gastroenterology, nothing coded or charged") prints a fixed detail, "the sentence does not hold all three", whenever
  the page gave a sentence, pass or fail (`/home/claude/cpt-r41-20261204/release/live_check_r41.py`, line 900). On live
  the row passed (`ok: true`) with that detail. The verdict is right; only the detail misreads.
- **Declared Known limits that showed:**
  - "The paid checks ran on a test copy, not on live; the live check's walk is one short vein document": on live,
    release 4.1 coded one vein document (one round) and stopped one GI note; everything else of its coding is the paid
    checks' evidence on a test copy.
  - "Code it" and "Don't code it" pressed before live by the revision's suite alone: neither was pressed on live by a
    person during the act. The first hour holds no request to `/api/encounters/{id}/retry` (a person's "Code it") and one
    to `/api/encounters/{id}/not-coded` — the live check's agent, refused 409; its one `POST /ops/encounters/{id}/retry`
    went to the customer host, where `/ops/` answers 404 (consistent with the walk's probe of the console's routes with
    its own ids). The first of each on the installed image is still a member's.
  - Any write between the reading app ran on and the post-check would have stopped it for good: none came — no document
    was made, and besides the declared rows (`expected-r41.txt`'s 32, and `audit_events` 2,855 → 2,859 by its four
    `account.provisioned`) only set-aside rows moved: the scan's sign-in, access record and three rate windows; the
    bariatrics provisioning's last audit (`account.provisioned` at 18:59:23Z, before the scan); the new web's connection
    ages; and `password_hashes_digest`, judged instead by `r41_password_others` (unchanged).
- **Declared Known limits in force and not exercised by any check of the act**: TOLD 3's and TOLD 10's limits and the
  specialty check build's own; a surgical note in a Gastroenterology practice may stop for a person (D664 — seen in the
  paid checks on GI-210, not on live); the CMS facts lapse for dates of service from 2027-01-01 (from that date a round
  is sent none, with no warning, until a later release pins CMS's 2027 files).
- The switch-back's declared limits (Rollback per phase, 1 to 6) were not met: no switch-back ran.

## For the owner

**The two synthetic documents the live check left in the Vascular surgery (vein) practice** — both uploaded by its
review agent (review-agent-vein), no member's; by title and state only:

| title | id | state when last read (WALK UPLOADS OK, 19:09:05Z) | the declaration's answer |
|---|---|---|---|
| "Live check document A" | `fc7e09e6-e8ca-4180-8cfa-1fcf7699b861` | `other_specialty`: stopped before coding, the page reading "Other specialty?"; nothing coded or charged | **"Don't code it"** (final, never charged) — only while it reads "Other specialty?" and only after WALK UPLOADS OK, which passed at 19:09:05Z and was told to the owner at about 19:09Z. Not "Code it": that would code a GI note in the vein practice at our provider cost. Only a person at the practice can choose (the agent is refused 409; the console offers no choice). |
| "doc-1" (the vein walk's document, under its neutral name) | `163c7c81-2b0c-4e0a-a26f-02fad0f97e00` | `ready`: coded in one round; the walk's approvals undone, so it waits in the practice's queue | **Leave it as it is**: an answer to a question on it would start a new coding round at our provider cost. |

Their states after 19:09:05Z are not read by this report; in the first hour no person chose on either (no retry
request; the one not-coded request was the agent's, refused).

**Each new owner's first-password deadline** — the provisioning receipt's `started_at` plus 72 hours, never its
`finished_at`:

| owner | practice | receipt | `started_at` | choose a password by |
|---|---|---|---|---|
| owner-vein | Vascular surgery (vein) | `provision-20261205T185912501377Z.json` | 2026-12-05T18:59:05Z | **Tuesday 2026-12-08 18:59:05Z** (10:59:05 PST) |
| owner-bariatrics | Bariatrics (weight loss) | `provision-20261205T185924440382Z.json` | 2026-12-05T18:59:17Z | **Tuesday 2026-12-08 18:59:17Z** (10:59:17 PST) |

The one-time passwords are in root-only files, named here by path only:
`/etc/cpt-studio/initial-credentials-vascular-surgery-vein.json` and
`/etc/cpt-studio/initial-credentials-bariatrics-weight-loss.json`. After the deadline the written password is refused
exactly like a wrong one; an operator's reset of it on the console gives a new one and a new 72 hours. The app counts the
72 hours from a stamp made inside the phase, seconds after `started_at`, so these times are on the safe side. D673
records the owner told Tuesday 2026-12-08 18:59Z for both, at about 19:09Z. The agents' credentials, by path only:
`~/.cpt-studio/agent-credentials-vascular-surgery-vein.json` and
`~/.cpt-studio/agent-credentials-bariatrics-weight-loss.json`.

## Rollback

Not needed. The switch-back — `act_r41.sh switch-back`, `--billing off`: release 4's pair (`10120c4399f6`, its image
kept) back on 9150 with the current six settings — stays available, its limits the declaration's (Rollback per phase,
1 to 6), with the stopped documents counted and named and the documents holding an Excel export listed immediately
before any run of it (RUNBOOK-r41.md item 12): "Live check document A" is one of the stopped while it reads
`other_specialty`; the walk's document `163c7c81-2b0c-4e0a-a26f-02fad0f97e00` holds the act's one Excel export (its
approved Excel, 201, still listed on it after the walk undid its approvals), so item 12's Excel listing names it while
the document is kept, and release 4's scan as the vein agent with `--encounter 163c7c81-2b0c-4e0a-a26f-02fad0f97e00`
(item 12's command) is where limit 3's one difference is expected. Columns 0030 and 0031 stay either way.

## What is left

1. **PR #1560** (`docs/cpt-r41-declaration-20261205`: the swap restore's declaration `f4cb93e5`, this act's declaration
   `e183c6d6`, and this report once committed) merges through `scripts/merge-pr.sh` once main's required check is green
   again (D671, D673). Its state today is not read here.
2. **The filelock fix**: the QuillMD rebuild's `rebuild/requirements.txt` pins `filelock==4.2.1`; its 30 advisories
   (fixed in 4.3.0) fail main's required "Fresh application tests" for every PR. The fix is the rebuild's own dependency
   stage, 4.2.1 → 4.3.0, through its own process, told to the owner as a finding (D673) — not part of this release.
3. **The close-out reap** (RUNBOOK-r41.md 11.10; AGENTS.md close-out hygiene: nothing filled kept; `shred -u -n 3 -z`,
   exit codes checked), now that this report names them:
   - the vein walk's downloads, under `/home/claude/cpt-r41-20261204/release/act/vein-walk-r41/documents/doc-1/`:
     `163c7c81-2b0c-4e0a-a26f-02fad0f97e00-draft.pdf` (64,737 bytes, sha256 `6277c81a…`), `…-approved.pdf` (63,691,
     `cc8c872e…`) and `…-approved.xlsx` (18,128, `ea61ea55…`); its `browser-downloads/` folder is empty;
   - the walk's document copy, `/home/claude/cpt-r41-20261204/release/act/walk-doc-r41/doc-1.txt` (1,853 bytes,
     `469bc59e…`);
   - the paid ledgers' 18 document copies, `/home/claude/cpt-r41-20261204/release/act/paid-r41/L1` to `L3/<pair>/doc-*`
     (copies of the package's synthetic paid documents), for the lead's call with the package's own;
   - this release's staged scratch, moved into the session sandbox for its shred and not shredded since
     (RUNBOOK-r41.md item 10: a folder is gone only once shredded): `/tmp/claude-1000/s/627461226003/scratchpad/reap-r41/`
     (release-review r1 to r4; 7,887,330 files and 68,235 links, 109,884 of the files byte-identical to the document
     copies above, all `.txt`) and `/tmp/claude-1000/s/627461226003/scratchpad/reap-d662/` (the D662/D663 lens and lead
     scratch; 364,660 files and 110 links, 16,565 of them byte-identical to the document copies above: 15,685 `.txt`,
     880 `.pdf`) — counted 21:27Z to 21:54Z, matched by sha256, none read. All synthetic. Each is shredded unit by unit
     through `scripts/reap-session-scratch.sh`, its 267,674 and 24 files at mode 0 (the window's inert pass) made
     readable first, every refusal or failure escalated, and only then the emptied folders and links removed; until
     then they are left, not gone (/tmp's boot cleanup deletes without shredding);
   - the flat credentials files made for the scan, the walk and the live check (RUNBOOK-r41.md 11.8's
     `~/.cpt-studio/agent-flat-<specialty>.json`; the GI one named in GATES-r41.md), never opened or listed here, for the
     lead's call.

   The evidence stays: `vein-walk-r41/evidence.json` (ids, states, checks and hashes; none of its 145 strings of 25
   characters or more holds a 25-character run of the walk document's text — counted, not read), the live check's and
   the scan's folders, the ledgers and their judgments.

## Notes for the next release

- **The live check's stop-sentence detail** (`live_check_r41.py` line 900): name what the sentence lacked on a fail, and
  say it holds all three on a pass.
- **Keep each gate's console as a file.** `baseline_diff_r41.sh`'s console was not kept, so D672's "253 rows exact" is in
  no file (it equals the reading's 308 rows less the 20 set aside and the 35 coding rows); nor is `walk_paid_r41.py`'s:
  11.8's command redirected only `walk.cjs`'s output (`console-vein-walk.txt`), so WALK PAID OK is D672's record, and
  `vein-walk-r41/` existing shows only that the gate passed; nor the swap restore's door transcript (its 16:31:50Z to
  16:31:57Z and exit 0 are D668's; `readings/` holds the readings before and after); nor either MAIN_DIFF reading's
  console; nor the 11.8 told line's words (D673 records what it said).
- **Print a status on its own line.** MAIN_DIFF's console line printed `$?` after a `$(date -u …)` in the same `echo`,
  so it printed date's status (0) whatever the diff returned. Take `rc=$?` on its own line straight after the diff,
  print it, keep the line in a file, and read main again before app, as D671 planned.
- **Tell the switch time from the act's own start.** The owner was told "around 19:30Z" and the switch came at
  18:55Z — harmless under the stay-off, but not what the owner was told.
- **Write D671's path into the runbook** as a recorded alternative for when main's required check is red for another
  product: the act from the declaration's branch commit, MAIN_DIFF read and kept at the act's start and before app, the
  PR merged after the act.

## Every receipt and log, by path

sha256, first 16 hex.

**The declarations and the sheet**

| path | sha256 |
|---|---|
| `/opt/meddoc-pro/.worktrees/cpt-r41-act-20261205/docs/foundation/mutations/20261205-cpt-studio-release-4-1-install.md` (commit `e183c6d6`) | `a953b23e998961ec` |
| `/opt/meddoc-pro/.worktrees/cpt-r41-act-20261205/docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md` (commit `f4cb93e5`) | `dd201a4312cdede5` |
| `/home/claude/cpt-r41-20261204/release/RUNBOOK-r41.md` | `98217f0dea0f5a2d` |

**The installer's receipts and their logs** (`/home/claude/cpt-studio-install-20261023/`)

| file | sha256 |
|---|---|
| `preflight-20261205T185218546181Z.json` | `cc82edf58e1c131a` |
| `preflight-20261205T185211843422Z-01-nginx-t.log` | `f451196186d3b487` |
| `image-20261205T185254935201Z.json` | `b59a5dc41515fd46` |
| `image-20261205T185230941738Z-01-docker-build.log` | `e43f90664fada8d3` |
| `converter-20261205T185312522476Z.json` | `849afde1a9f9204c` |
| `icd10cm-tables-20261205T185325598887Z.json` | `da4659a254219b4d` |
| `cms-facts-20261205T185411691194Z.json` | `1e26d96ee6afb5fa` |
| `cms-facts-20261205T185337001846Z-01-import-cms-mue-practitioner-2026-Q1.log` | `ff7f64dfa8afbf1c` |
| `cms-facts-20261205T185337001846Z-02-import-cms-mue-practitioner-2026-Q2.log` | `0f94e49efed7aa53` |
| `cms-facts-20261205T185337001846Z-03-import-cms-mue-practitioner-2026-Q3.log` | `8f40e7e5d442bf12` |
| `cms-facts-20261205T185337001846Z-04-import-cms-mue-practitioner-2026-Q4.log` | `63b59da7a3fa6d67` |
| `cms-facts-20261205T185337001846Z-05-import-cms-hcpcs-modifiers-January-2026.log` | `df85ad46434f0dba` |
| `cms-facts-20261205T185337001846Z-06-import-cms-hcpcs-modifiers-April-2026.log` | `5d9da86d35acd4e1` |
| `cms-facts-20261205T185337001846Z-07-import-cms-hcpcs-modifiers-July-2026.log` | `48cef75b64521d73` |
| `cms-facts-20261205T185337001846Z-08-import-cms-hcpcs-modifiers-October-2026.log` | `aaa016fbfda3f7de` |
| `preflight-20261205T185433076472Z.json` | `11df13799c2bd042` |
| `preflight-20261205T185427945405Z-01-nginx-t.log` | `2709b58aadd752b7` |
| `app-20261205T185744468247Z.json` | `2a5b7b2e6572eeba` |
| `app-20261205T185454936726Z-01-migrate.log` | `6b43c38547db6c11` |
| `app-20261205T185454936726Z-02-nginx-t.log` | `89922e6546ebec1c` |
| `passages-20261205T185822936431Z.json` | `62299bb38f97f8eb` |
| `passages-20261205T185811936286Z-01-passages-01.log` | `bf6730733eb22863` |
| `passages-20261205T185811936286Z-02-passages-02.log` | `b8497b00f3fac8c7` |
| `passages-20261205T185811936286Z-03-passages-03.log` | `c83f55c67ca0020e` |
| `license-note-20261205T185839529050Z.json` | `23dd20883c1c07c5` |
| `verify-20261205T185851998644Z.json` | `9110e6fb5c122fe4` |
| `provision-20261205T185912501377Z.json` | `311d6e4ec089ac02` |
| `provision-20261205T185905953365Z-01-provision.log` | `5a867f49ac215bea` |
| `provision-20261205T185924440382Z.json` | `efc0ac30a37f0c92` |
| `provision-20261205T185917723265Z-01-provision.log` | `3694462d05fdb062` |

App's kept container logs of release 4's pair, as its receipt names them:
`/var/log/cpt-studio/containers/web-10120c4399f6-20261205T185743Z.log` (`695046d6daaef76d`) and
`/var/log/cpt-studio/containers/worker-10120c4399f6-20261205T185743Z.log` (`fdcc003be4566a2c`).

The converter receipt's replaced log of release 4's converter (`details.replaced_log`):
`/var/log/cpt-studio/containers/converter-10120c4399f6-20261205T185304Z.log` (0 bytes; 1 line dropped, none kept;
`e3b0c44298fc1c14`, the empty file's). The installer's one-shot log, named in all twelve receipts' `oneshot_log.files`:
`/var/log/cpt-studio/oneshots-20261205.log` (root-only, not read here) — 77 lines from the act's twelve phases
(preflight 6, image 6, converter 2, icd10cm-tables 3, cms-facts 18, preflight `preapp1` 6, app 11, passages 5,
license-note 3, verify 5, provision 6 and 6), each phase's `oneshot_log.sha256` in its receipt; overflow 0.

**The act's logs, consoles and readings** (`/home/claude/cpt-r41-20261204/release/act/`)

| file | sha256 |
|---|---|
| `act-r41-preflight.log` | `d9be32f005e28f7a` |
| `act-r41-image.log` | `56be79fceeaff9bf` |
| `act-r41-converter.log` | `349fa51baeedbca8` |
| `act-r41-icd10cm-tables.log` | `15363d3827c02da1` |
| `act-r41-cms-facts.log` | `c665ba3de3bf4888` |
| `act-r41-preflight-preapp1.log` | `0f32793551f05986` |
| `act-r41-app.log` | `d279ab490289a484` |
| `act-r41-passages.log` | `3ee443724d57bf1a` |
| `act-r41-license-note.log` | `9fcd805a4629ad76` |
| `act-r41-verify.log` | `dde316697bafaea9` |
| `act-r41-provision-vascular-surgery-vein.log` | `d4255dbc8dd0df5c` |
| `act-r41-provision-bariatrics-weight-loss.log` | `c8a00cb8eea6617b` |
| `console-preflight-20261205T185210Z.txt` | `28150e83ffce5cc6` |
| `console-image-20261205T185229Z.txt` | `c058045aa15fec2e` |
| `console-converter-20261205T185303Z.txt` | `50bb6c769cd2e6c8` |
| `console-icd10cm-tables-20261205T185322Z.txt` | `685cbd2c8315e9ff` |
| `console-cms-facts-20261205T185336Z.txt` | `e5b78792e0a865ea` |
| `console-preflight-preapp1-20261205T185427Z.txt` | `f598cf8ce617b468` |
| `console-pre-app-preapp1.txt` (byte-identical to `pre-app-r41-340f7c4cadce-preapp1.log`) | `c331393611980c0f` |
| `console-app.txt` | `fb1c59ec3047ca6b` |
| `console-passages.txt` | `a4dba339bca6c33d` |
| `console-license-note.txt` | `a4ebdb138e3b453a` |
| `console-verify.txt` | `e97f58f090c0bff0` |
| `console-provision-vascular-surgery-vein.txt` | `b7cbe0329e0fd30b` |
| `console-provision-bariatrics-weight-loss.txt` | `465e2eabbdeef93e` |
| `declared-baseline-r41.txt` (byte-identical to `readings/item8-baseline-20261205T174823Z.txt`) | `05e2b883b396c186` |
| `before-app-deltas-r41.txt` | `757ec5d2d8145447` |
| `expected-r41.txt` | `fe970201fc4b8b4d` |
| `baseline-r41-before-preflight-20261205T185201Z.txt` | `7b233e138013b04d` |
| `baseline-r41-before-preflight-20261205T185201Z.verdict` | `6b82ed88407d7175` |
| `baseline-r41-pre-app-20261205T185438Z.txt` | `54a448c9a4ddb28c` |
| `pre-app-r41-340f7c4cadce-preapp1.log` | `c331393611980c0f` |
| `baseline-r41-after-20261205T190538Z.txt` | `04cbf1e8664a73c5` |
| `post-check-r41-20261205T190538Z.log` (byte-identical to `console-post-check.txt`) | `553e7a9588e5e9ab` |
| `post-check-app-facts-20261205T190538Z.json` | `44e41c43a18e6089` |
| `post-check-made-since-20261205T190540Z.txt` | `bc15fa13d53dbdcc` |
| `scan-r41-20261205T185937Z/scan-evidence.json` | `2591f17a4899a05b` |
| `scan-r41-20261205T185937Z.console.txt` | `dcf97ee837f1fc02` |
| `vein-walk-r41/evidence.json` | `e72e7a3b290c679e` |
| `console-vein-walk.txt` | `a74061e0124aa962` |
| `live-check-r41-20261205T190822Z/summary.json` | `a1ed59835d3cbccd` |
| `live-check-r41-20261205T190822Z/answers.jsonl` | `803251a3a34b41ff` |
| `live-check-r41-20261205T190822Z.console.txt` | `e8c172b3c16c7b25` |
| `console-walk-uploads.txt` | `69335ce48b39b2b5` |
| `console-access-report.txt` | `cb9f936b98ae3286` |
| `GATES-r41.md` | `7b6b59176c137bb4` |
| `held-check-20261205T081356Z.log` | `8c0d4d6714c5877e` |
| `walk-check-gi01-20261205T081433Z.log` | `df1aded5048dba05` |
| `readings/pre-swap-reading-20261205T163042Z.txt` | `20c66e582813f197` |
| `readings/pre-swap-recheck-20261205T163145Z.txt` | `4cecb3356e889784` |
| `readings/post-swap-reading-20261205T163205Z.txt` | `f8286e93528d736f` |
| `readings/item8-cotenants-20261205T174823Z.txt` | `f73807345f415137` |
| `readings/item8-db-line-20261205T174823Z.txt` | `d940565e723890a5` |
| `readings/fetch-head-cpt-spec-20261205T185127Z.txt` (MAIN_DIFF's 18:51:27Z fetch record, 102 bytes) | `5b5a5e5877a54ce3` |
| `paid-r41/L1/PAID-LEDGER.jsonl` | `ae11a5d814a1bf3f` |
| `paid-r41/L1/JUDGMENT.md` | `1e9b555ee3fec98d` |
| `paid-r41/L2/PAID-LEDGER.jsonl` | `158a83e7c6108bb0` |
| `paid-r41/L2/JUDGMENT.md` | `6f74f52ef87e14a2` |
| `paid-r41/L3/PAID-LEDGER.jsonl` | `3a3e0ca2a70ecdc6` |
| `paid-L1-vein-20261205T101326Z.out` | `1bebf0ded7a61772` |
| `paid-L1-bariatrics-20261205T101649Z.out` | `36c6bdf6549b6142` |
| `paid-L1-specialty-20261205T102022Z.out` | `8020fda8711d19f7` |
| `paid-L1-specialty-2-20261205T102238Z.out` | `fce1b2b793e952aa` |
| `paid-L1-specialty-3-20261205T102324Z.out` | `23bb1e6b069d087d` |
| `paid-L1-acc41-s-and-i-20261205T102629Z.out` | `3b7dd11e81911b9b` |
| `paid-L2-acc41-s-and-i-2-20261205T125109Z.out` | `55719a8f25df8a2b` |
| `paid-L2-acc41-controls-1-20261205T125658Z.out` | `d27dd9e2b8e646d8` |
| `paid-L3-acc41-controls-1-2-20261205T144120Z.out` | `0585cf88f679b2ce` |
| `paid-L3-acc41-controls-2-20261205T144333Z.out` | `78b18c1935299ed8` |
| `inert-listing-20261205T094241Z.txt` (0 bytes) | `e3b0c44298fc1c14` |
| `inert-listing-20261205T122139Z.txt` (0 bytes) | `e3b0c44298fc1c14` |
| `inert-listing-20261205T141245Z.txt` (0 bytes) | `e3b0c44298fc1c14` |
| `inert-listing-20261205T170127Z.txt` (0 bytes) | `e3b0c44298fc1c14` |
| `inert-listing-20261205T181810Z.txt` (0 bytes) | `e3b0c44298fc1c14` |
| `pr1560-fresh-tests-47552818670.log` (PR #1560's "Fresh application tests" job log) | `fc4aaea136ea4180` |

**The told messages** (`/home/claude/cpt-r41-20261204/decl/`; the four sent texts equal the declaration's sha256)

| file | sha256 |
|---|---|
| `TOLD-as-sent-20261205T144800Z.md` (7,937 bytes) | `ffa15a07b78e9176` |
| `WINDOW-MOVED-as-sent-20261205T162342Z.md` (826 bytes) | `9617c17a29d9ff31` |
| `CORRECTION-as-sent-20261205T174419Z.md` (2,250 bytes) | `9495b5014062717d` |
| `RESIDUAL-CORRECTION-as-sent-20261205T181432Z.md` (707 bytes) | `aadc90ea69241b83` |
| `OWNER-REPLY.md` | `25fea7753e40e6a1` |

Not sent texts: `TOLD-sent-20261205.md` (7,924 bytes, `590fc0ea11ff6093`), the path D666 records as the message's
words, is the draft reworded before sending, not the text (the declaration says so); `TOLD-draft.md` (6,588 bytes,
`4dcfd24616485ec7`) is an earlier draft.

**Elsewhere**: the window's health check, `/opt/meddoc-pro/docs/preflight-reports/preflight-20261205T185152Z.md`
(`7c408a78b64d8803`); the lead's decisions D654 to D673,
`/home/claude/cpt-studio-completion-20261106/gemini-migration/DECISIONS.md`;
the rehearsal's result, `/home/claude/cpt-r41-20261204/rehearsal-2/RESULT.md` (`85445738ec52ad99`), written from
`rehearsal-2/logs/rehearsal.log` (`e8883803e3c40250`) and `rehearsal-2/harness/logs/rh.log` (`3cabf5d17458f42f`), its
console `/home/claude/cpt-r41-20261204/rehearsal-2-all-20261205T082158Z.out` (`2a66adc3698a8147`); D664's
package-test summary, `/home/claude/cpt-r41-20261204/release/scratch/test-work-20261205T134119Z/summary.txt`
(`e43174a9e402abbf`); D618's suite summary, `/home/claude/cpt-spec-20261203/merge-main/suite/logs/suite.summary`
(`d36fe18f233b1ea5`); release 4's report, the form followed,
`docs/deploy-reports/20261202-cpt-studio-10120c43-release-4-install-and-live-check.md`.
