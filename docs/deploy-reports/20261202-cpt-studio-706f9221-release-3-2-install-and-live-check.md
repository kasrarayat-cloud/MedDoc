# CPT Studio release 3.2 (04cce3303c02 to 706f9221a313): the install of 2026-12-02 and the live check

Release 3.2 — the owner's accuracy fixes (ICD-10 `checker`, the coder's instruction and logic repairs) and the rotation
of the coder's key to the owner's new one — was installed on cpt.quillmd.com on 2026-12-02 between 14:07Z and 14:27Z,
by the lead (session 799ffbc5), under the ruled declaration
`docs/foundation/mutations/20261202-cpt-studio-release-3-2-install.md` (merged as `78a1073e`, PR #1550), continued under
its new version (`9834d8538`) after two stops before app, both judged. Every phase ran through
`scripts/run-ruled-mutation.sh` from the detached act checkout `cpt-r32-act-20261202`. No 5xx; no session ended; the
clinical counts unchanged by the act.

**Not asked: D458.** Class (c) items were not put to the owner; the owner was told, not asked (STATE.md records this session's
id against the act).

## The revision

- Release: `706f9221a31307a2a6e29f41cce1863a51a2a84f` (PR #1548's merge commit), image `cpt-studio:706f9221a313`
  (`sha256:f1510e4bb15b…`), replacing release 3's pair (`04cce3303c02`, image `2aed78f1ad9d…`, kept with its revision).
- Settings, as declared: `CPT_STUDIO_ICD10=checker` (release 3: `on`), `AUTO_ANSWER=off`, `FEATURE_SPECIALTIES=all`,
  `ANSWER_EFFORT=high`. No migration (release 3's 0022–0028 stay applied). The CMS reference facts stay dormant.
- Citations, each by its full sha and both views: `706f9221a` — `CI` success (46883511440), `cpt-studio` success
  (46883511360), `secrets-scan` success (46883511356); the declaration's merge `78a1073e` — `CI` success (46893551419),
  `secrets-scan` success (46893551613; `CI` was still running at step b and was read again to completion before app).

## Before the window

The test copies of the owner's two accuracy runs (`cptg-*` on 9940 and 9942) run as uid 10150, and the installer's
preflight refuses while any process outside CPT Studio runs as that uid: the first preflight (14:07:31Z) exited 1 on
exactly that. Both copies were taken down with their data kept, and preflight ran again (`TAG=testcopies-down`) clean.
Release 4's package now carries this as a step (take every `cptg-*` down first, and check none runs).

## The act, phase by phase (UTC, the logs' own times)

| phase | start | end | exit |
|---|---|---|---|
| preflight | 14:07:31 | 14:07:43 | 1 (the test copies, above) |
| preflight (`testcopies-down`) | 14:08:20 | 14:08:31 | 0 |
| key-copy | 14:08:37 | 14:08:43 | 0 |
| secrets | 14:08:44 | 14:08:50 | 0 |
| image | 14:08:56 | 14:09:22 | 0 |
| converter | 14:09:26 | 14:09:37 | 0 |
| preflight (after converter) | 14:09:43 | 14:09:54 | 0 |
| pre_app_r32.sh | 14:09:54 | — | **STOP 1**: the database's `memory.swap.max` read `max` |
| ruled act: swap restore | ~14:11 | — | 0 (below) |
| preflight (`swap-restored`) | 14:11:14 | 14:11:25 | 0 |
| pre_app_r32.sh | 14:11:25 | — | **STOP 2**: BASELINE DIFFERS |
| continuation declaration committed | 14:12:55 | | `9834d8538` (baseline re-read 14:12:32Z) |
| image (continuation) | 14:13:08 | 14:13:29 | 0 |
| converter (continuation) | 14:13:30 | 14:13:36 | 0 |
| preflight (`continuation`) | 14:13:42 | 14:13:53 | 0 |
| pre_app_r32.sh (`continuation`) | 14:13:53 | 14:13:56 | **PRE-APP PASS** |
| app | 14:14:07 | 14:16:53 | 0 — blue/green 9150 → 9151, S1 14:14:19Z, S4 14:14:27Z; 299 availability samples, 0 not 200 |
| passages | 14:17:06 | 14:17:22 | 0 |
| verify | 14:17:22 | 14:17:33 | 0 |

### The two stops before app, both judged

1. **The swap limit.** A host reset had put `cpt-studio-db`'s cgroup `memory.swap.max` back to `max` (as on
   2026-11-30); the container's own configuration was unchanged (512m/512m, started 2026-11-26T06:48:03Z). It was
   restored to `0` in place — `docker update --memory 512m --memory-swap 512m cpt-studio-db`, no restart — under its own
   ruled declaration, `docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md`, committed `61aa5a9fd` at
   14:10:56Z, before the act.
2. **BASELINE DIFFERS.** The declaration's own baseline (read 13:11:31Z) had recorded that same `max` — the lead's miss
   at the baseline read. Per R2P-5 the act continued under a new version of the declaration: the baseline re-read at
   14:12:32Z and committed with a continuation note as `9834d8538` (14:12:55Z) in the act checkout, before the continued
   phases; image, converter, preflight and pre_app ran again under it. Release 4's package now reads the swap limit
   before its baseline and has a SWAP RESET verdict of its own.

Both declarations' commits precede their acts, and this PR carries those original commits unchanged.

## The live check (step f)

`live_check_r32.py`: **45 of 45**, 14:17:39Z–14:17:40Z, against revision `706f9221a`; no upload (the walk is its own step).

## The post-check (step g)

`post_check_r32.sh` at 14:24:40Z, judged against the continuation's declared baseline (14:12:32Z) and an empty
expected-deltas file: **unexpected differences 0**; health ok (digest `0341d2a71300a45b`, database ok); every judged
co-tenant at its expected status; the ingress at its pinned after state; the web 1g with no swap, started at S1, no
restart, `oom_kill 0`; one gunicorn master and four workers; the worker on the revision, started at S4, no restart;
the converter on the revision's image with no network; the database container as declared, unchanged; the four
settings named in the app's receipt and in both containers, ICD10 `checker`; no security event; the record equation
holding; every sub-check exit 0.

## The key's rotation, by metadata only

- The source: the owner's new key file as declared — root, 0600, 125 bytes, written 2026-12-02T06:03:00Z (D518).
- The copy before: the old copy (inode 986538), removed by key-copy at 14:08:38Z.
- The copy after: inode 1028518, 10150:10150, 0400, 125 bytes, written 2026-12-02T14:08:46Z, inside the act's key
  window (from 14:08:37Z); no staged copy left.
- The secrets receipt names the key name only (`ANTHROPIC_API_KEY`). The worker that reads it started at S4,
  2026-12-02T14:14:27Z. The walk's two sends answered 200 with it.

## The walk (paid)

Document `60bdff4f-ef91-4945-b7f3-8fc7cdb4fc5f` (the synthetic walk document, a reviewer of a Gastroenterology
practice), 14:25:02Z–14:26:43Z: uploaded once (201), coded by the new worker with the rotated key (phase done after 11
polls), release 3's keys present, two diagnoses listed (ICD-10 `checker` read, stored and shown): **8 of 8 checks**.
Its one round's two sends, both `succeeded`, HTTP 200, usage as reported in the final message:

| send | input tokens | output tokens |
|---|---|---|
| coding_reader | 10,980 | 5,418 |
| coding_checker | 12,137 | 5,070 |

## The hour after

`access_report_r32.sh` after S3 + 1 h: **no 5xx** from release 3.2's web in its first hour to any request but
`/health/` (the hour before: 0, context only); `/health/` 5xx after the availability record's end: 0 — none to judge.

## The live database's two memory readings

| read | usage | memory.events (low, high, max, oom, oom_kill, oom_group_kill) |
|---|---|---|
| 13:38:26Z, before | 152.8 MiB / 512 MiB | 0, 0, 0, 0, 0, 0 |
| 14:24:53Z, after | 156.8 MiB / 512 MiB | 0, 0, 0, 0, 0, 0 |

## The baseline read afterwards (step k)

`baseline_r32.sh` at 18:31:03Z, compared with the post-check's after reading (14:24:40Z). Every difference is named,
and none is unexplained:

- **The walk**: 1 document, its 1 round, its 2 sends.
- **The owner's 120 (D517)**, run on the owner's dashboard 14:29:40Z–15:26Z after the act, under the owner's own file names: 120
  documents, 139 rounds (120 first rounds and 19 after answered questions, with 21 answers), 278 sends.
- Together: encounters 105 → 226 (+121), revisions and source files +121, rounds 16 → 156 (+140), code jobs +140 (all
  succeeded), provider runs 319 → 599 (+280, all sent and succeeded), coding answers 0 → 21; the new encounters' states
  114 ready and 7 needing review; audit events 1,579 → 2,839 (+1,260 — exactly the sum of those documents' created,
  queued, done, counting, sending, finished and answers events).
- **Ordinary use**: 7 more login attempts, 4 live sessions, and the access, repeat and rate-window records of those
  requests; the web's database connections re-aged; table sizes grown with the rows above.

## Rollback

Not needed. The switch-back named in the declaration (release 3's pair, in its own modes) stayed unused; release 3's
image is kept with its revision, and release 4's package returns release 3.2's pair if its own switch-back is needed.

## Notes for the next release

Two lessons from this act are now steps in release 4's package: take every test copy down before preflight (uid 10150),
and read the database's swap limit before the baseline — restoring it under its own ruled act before a baseline is
taken, never after.
