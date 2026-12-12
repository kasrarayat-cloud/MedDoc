# CPT Studio release 4.3 (44653d9de10b to acd18b7a8eba): the bulk upload installed live on 2026-12-12 - one window, the post-check, the live check and the first hour

**Outcome.** Release 4.3 ("Upload many": up to 20 PDF files a batch) was installed in one window on 2026-12-12. It went
through the ruled-act door, each phase's receipt read before the next. The blue/green switch ran from 9150 to 9151 at
04:03:57Z: 307 availability samples were taken during it, and none was other than 200. Every check after the install
passed:

- verify;
- the post-check, every section exit 0, with 0 unexpected differences against an empty EXPECTED;
- the live check, 67 of 67;
- the first hour's access report, with no 5xx outside /health/.

No database row was declared to move, and none did. Billing stayed off and Dictation stayed exactly as release 4.2 left
it. The install cost nothing.

## The revision, the declaration and the citations

- **The revision** is `acd18b7a8ebac82dabc9abef711826876e53506d`, the merge of PR #1569
  (`feat/cpt-bulk-upload-20261202`) at 2026-12-11T15:36:37Z. It was cited on `main` by full sha and by branch, both
  views agreeing with nothing else in flight (D849). Each of these runs ended `success`:
  - CI `48815511565`
  - cpt-studio `48815511738`
  - secrets-scan `48815511595`
- **The rehearsal** passed on its second run. REHEARSAL PASS came at 2026-12-11T16:18:43Z: live0, forward, bulk, back
  and again each passed every gate, and every load sample was 200 (`/home/claude/cpt-r43-20261211/rehearsal-all-2-20261211.out`).
  - The first run had stopped at 15:52:25Z because the harness sent no `workspace`.
  - The derivation spec was repaired and re-pinned before the second run.
- **The declaration** is `docs/foundation/mutations/20261212-cpt-studio-release-4-3-install.md` (sha256 `cfad9069ff1632cc...`).
  - It was committed as `f374e6728218` at 2026-12-12T02:00:31Z, two hours before the window opened. Its Baseline was
    read at 02:00:10Z.
  - It reached `main` through PR #1571, whose merge commit is D = `0b5d3933b63e874d0b9b9d85a6653bca29ee6562`
    (03:36:57Z). Its body is byte-identical to item 8's final text.
  - D's runs, read by full sha and by branch: CI `48926106578` success, secrets-scan `48926106540` success.
- **D against the revision.** D differs from the revision in 3 files:
  - the two declarations in `docs/foundation/mutations/`;
  - the rebuild app's Django pin. PR #1571's first CI failed the rebuild's Django audit on 9 advisories against
    5.2.17. PR #1572 (Django 5.2.20) merged first, and main was then merged into the declaration branch with the
    declarations byte-unchanged.

  Nothing under `cpt-studio/`, the door or the co-tenant check moved. `main_diff_r43.sh` read rc 0 three times
  (02:00:12Z, 03:36:41Z, 04:00:41Z).

## The window (2026-12-12, opened 04:00:52Z)

Before the first phase:

- The preflight report was `docs/preflight-reports/preflight-20261212T040052Z.md`: report-only, GO. Disk was at 90%
  with 57 G free, there was no OOM, nothing was unhealthy, and every co-tenant answered its expected status.
- QUIET-HOLD was set. There was no test copy, test-only volume or rehearsal container, and both suite slots were free.
- The inert pass made 7,874 copies of the package's scripts mode 000, leaving 0 readable.
- `baseline_diff_r43.sh` gave BASELINE PASS: 320 rows exactly and 39 coding rows. The dictation sweep count grew from
  12583 to 12825, which is the package review's SWEEP-1 rule at work: the count may only grow.

| phase | start | end | what it did (its receipt) |
|---|---|---|---|
| preflight | 04:01:38Z | 04:01:50Z | baseline recorded; no blocking problem (preflight-20261212T040146106398Z.json) |
| image | 04:01:57Z | 04:02:43Z | `cpt-studio:acd18b7a8eba` = sha256:fece926692ae, 46 s with the build cache warm (image-20261212T040240679093Z.json) |
| converter | 04:02:49Z | 04:03:00Z | release 4.2's converter replaced by the revision's image, no network (converter-20261212T040258867882Z.json) |
| preflight (TAG before-app) | 04:03:07Z | 04:03:18Z | read-only (preflight-20261212T040313099167Z.json) |
| pre_app_r43.sh | | 04:03:23Z | PRE-APP PASS: 52 migrations on live and 52 in the image, none pending; the sweep grows 12583 to 12829; jobs 0, runs 0 (act/pre-app-r43-acd18b7a8eba.log) |
| app | 04:03:36Z | 04:06:32Z | see below (app-20261212T040630098449Z.json) |
| verify | 04:06:57Z | 04:07:08Z | installed acd18b7a8eba verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy: 2 findings (D27) (verify-20261212T040704318776Z.json) |

What the app phase did:

- Its steps ran at S1 04:03:50.776Z, S2 04:03:54.341Z, S3 04:03:56.688Z, S4 04:04:00.694Z, S5 04:04:10.353Z and S6
  04:06:23.932Z.
- The switch applied at 04:03:57Z and https answered 200. quillmd-cpt went from `5939fd71656a` (STAGE_9150) to
  `994705fe8e61` (STAGE_9151), as declared.
- There was no migration, and none was declared.
- Install counts: 229 encounters, 140 coded; 0 unknown outcomes; 230 rows in the coding tables; 0 holds.
- The stored states were recomputed: 140 read, none changed.
- Dictation is `on` with both modes live under the 2026-12-06 ruling, VENDOR_DELETE is `hold`, and the grants read
  "nothing to grant".

The phase also reported "1 item for the owner". That is the installer's standing note that the Fable coding tables
already hold rows (CodeDecision 30, CodingAnswer 21, CodingRound 159, ExportArtifact 20). The installer expects 0 only
on a first install over an older revision, and those tables have held rows since release 3, so the note is benign and
nothing is owed.

verify's two TLS findings are the same two that release 4.1's and 4.2's verify named.

## Each declared row against what was read

The post-check ran at 04:14:20Z, ten minutes after S4: `post_check_r43.sh` against the declared baseline and an empty
EXPECTED (`act/post-check-r43-20261212T041420Z.log`).

| declared | read |
|---|---|
| database: no delta (EXPECTED empty) | **unexpected differences: 0**, against the reading app ran on (`baseline-r43-pre-app-20261212T040323Z.txt`, sha256 e43d275ba745b224); the after reading `baseline-r43-after-20261212T041421Z.txt` |
| clinical counts unchanged | encounters, documents, rounds, runs, answers, members, accounts and dictations identical; 0 member.list rows since S4 |
| the record equation | holds since S4: list, detail, original, report, bundle, billing and billing_csv each 0 = 0 |
| web and worker on the revision's image | web started at S1 and worker at S4; neither restarted; memory.events oom_kill 0; one gunicorn master and four workers, none started after S3 |
| ingress: quillmd-cpt to STAGE_9151; the quillmd vhost pinned | quillmd-cpt is 994705fe8e61 for 9151; the quillmd vhost is the pinned b3ab66023547; certificates as before; app.quillmd.com still served QuillMD's certificate |
| converter: the revision's image, sealed | fece926692ae, no network, healthy, read-only, the convert volume alone, no secret in its environment |
| release 4.2's image kept | 67be05b3d347 kept with its revision 44653d9de10b (the switch-back's way back) |
| the database container untouched | 1c5498b3aacc, started 2026-11-26T06:48:03Z: no restart |
| billing off | the settings as declared; /api/billing and /api/billing/activity.csv answer 404 |
| Dictation as release 4.2 left it | on; both modes live; 268 sweeps read since the Baseline, the standing counts one set throughout and every acted count 0 (SWEEP-2's rule) |
| security events | none but the scheduled maintenance's and the dictation sweeps |
| co-tenants | every judged co-tenant at its expected status (4 distinct codes) |
| the phases | image and converter ended ok before app, in order; verify ok after app; no secrets, cert, https-vhost or access act |

## The live check and the first hour

- **The live check** ran `live_check_r43.py --mode live` from 04:14:37Z to 04:14:40Z, with the GI agent's flat file
  passed by path. **67 of 67 checks passed** (`act/live-check-20261212T041437Z/summary.json`). Among them:
  - both hosts' health carried the revision's digest;
  - the shell carried `bulk.js` and `bulk.css` by this tree's hashes, 200 and immutable, along with the "Upload many"
    link;
  - `GET /api/session` with release 4.2's client header answered 409 `client_outdated`, so an open 4.2 page reloads;
  - `GET /api/bulk` signed out was treated as `/api/encounters` signed out;
  - as the GI agent, `GET /api/bulk` answered 200 (limit 20, needs_date 0, no documents);
  - the billing routes answered 404 with billing off;
  - the admin host's rows passed.
- **The install finished at 04:14:58Z.** QUIET-HOLD was lifted, and the owner was told in one line that CPT Studio is
  his and the members' to use again.
- **The access report at S3 + 1 h** ran `access_report_r43.sh act` at 05:07:16Z, with exit 0.
  - The hour after S3, cpt: 348 requests (2xx 320, 3xx 4, 4xx 24, 5xx 0); `GET /api/bulk` twice, p95 50 ms.
  - The hour after S3, admin: 43 requests, 5xx 0.
  - /health/ answered 316 times, set aside, 5xx 0.
  - The hour before S1, for context only: cpt 7 requests and admin 13, 5xx 0.
  - Verdict: **none to judge**.

## The cost

The install itself cost **none**. It made no provider call and no paid send. The paid evidence behind the release is
D835's $1.037: made-up typed PDFs on a test copy.

## Deviations and findings

- **SWEEP-1, found by the package review and confirmed live.**
  - The worker's dictation loop writes one `dictation.sweep` security event every 30 s, so comparing that row exactly
    would have read BASELINE DIFFERS forever.
  - The repair takes the count as may-only-grow before app (a fall DIFFERS) and judges every sweep by its content
    after app (SWEEP-2).
  - On live it read 12583, then 12825, then 12829. The review's other blocking finding (DRY-1) and SWEEP-2 were
    repaired and verified before the declaration.
- **The declaration PR carried one file outside the act's scope.** That was the rebuild app's Django pin, needed for
  #1571's CI (see the citations above). MAIN_DIFF's rule covers `cpt-studio/`, the door and the co-tenant check, and
  it read rc 0.
- **The disk stood at the 90% bar through the window**, with 57 G free. Scratch was reaped before the window, and
  again after.
- **LOW, a wording slip.** The access report's verdict line says "release 4.2's web" for the new web. The words came
  from release 4.2's script, but the counts are the new web's, read from S3. Fix it in release 4.4's derivation.
- **Before the window**, the early actcheck refused a working copy's filename. It was re-run on the copy at its DECL
  path. The inert walk had been slow because of staged reap folders: those were pruned, and the content check is now
  opt-in (DIGEST=1).

## Known limits (from the declaration; unchanged)

- The bulk upload has no switch: every practice has it once release 4.3 serves.
- Only made-up typed PDFs were paid-checked. No scanned or handwritten document was.
- A batch's work waits in the queue up to a day (BULK_QUEUE_DEADLINE) behind a practice's other work.
- No live batch was made. That the live bulk path works on a real practice's documents is NOT claimed.

## The owner items still open

None from this act. One item is for information only: the live QuillMD rebuild app still runs Django 5.2.17 (9
advisories). #1572 moved `main` to 5.2.20, and the live install is that app's own deploy, not this act.

## Close-out

- The act checkout `/opt/meddoc-pro/.worktrees/cpt-r43-act-20261212` (detached at D) is **kept**. It is the
  switch-back's package until release 4.4's act.
- Retired on both sides with `scripts/retire-branch.sh`, each confirmed by `git ls-remote` with 0 heads left:
  - `feat/cpt-bulk-upload-20261202`
  - `docs/cpt-r43-declaration-20261212`
  - `fix/rebuild-django-5-2-20-20261212`
- Their worktrees were removed: they held no changes, and the dry checkout's one untracked file was a byte-identical
  copy of the committed declaration.
- The rehearsal images `cpt-r43-test:*` are **kept**: four tags on three images, used by no container.
  - `docker rmi` is denied by the repository's permission settings, and no sanctioned removal path covers test tags, so
    their removal waits for one. Working around the deny with another spelling of the same command would be a bypass.
  - They are test-only builds and hold no data.

## Every receipt, log and console, by path

Receipts (`/home/claude/cpt-studio-install-20261023/`):
- `preflight-20261212T040146106398Z.json`
- `image-20261212T040240679093Z.json`
- `converter-20261212T040258867882Z.json`
- `preflight-20261212T040313099167Z.json`
- `app-20261212T040630098449Z.json`
- `verify-20261212T040704318776Z.json`

Act logs (`/home/claude/cpt-r43-20261211/release/act/`):
- `act-r43-preflight.log`, `act-r43-image.log`, `act-r43-converter.log`, `act-r43-preflight-before-app.log`,
  `act-r43-app.log`, `act-r43-verify.log`
- `pre-app-r43-acd18b7a8eba.log`
- `post-check-r43-20261212T041420Z.log`, `post-check-app-facts-20261212T041420Z.json`,
  `post-check-made-since-20261212T041422Z.txt`
- baselines: `baseline-r43-before-preflight-20261212T040128Z.{txt,verdict,console}`,
  `baseline-r43-pre-app-20261212T040323Z.txt`, `baseline-r43-after-20261212T041421Z.txt`
- `live-check-20261212T041437Z/summary.json`
- MAIN_DIFF: `main-diff-r43-20261212T020012Z.console`, `main-diff-r43-20261212T033641Z.console`,
  `main-diff-r43-20261212T040041Z.console`

Lead consoles (`/home/claude/cpt-r43-20261211/lead/`):
- `phase-preflight.console`, `phase-image.console`, `phase-converter.console`, `phase-preflight-before-app.console`,
  `phase-app.console`, `phase-verify.console`
- `pre-app.console`, `baseline-diff.console`, `inert-apply.console`
- `post-check.console`, `live-check.console`, `access-report.console`
- `item8/DECLARATION-final.md`, `item8/reading.txt`

Decisions: D849 and D863 to D869 in the lane's DECISIONS.md.
