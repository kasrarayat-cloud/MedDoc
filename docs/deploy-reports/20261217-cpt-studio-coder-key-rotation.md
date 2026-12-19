# CPT Studio — the coder key rotated to the owner's funded Anthropic account — 2026-12-17

**Declaration:** `docs/foundation/mutations/20261217-cpt-studio-coder-key-rotation.md`, committed 2026-12-17T23:40:26Z
(`f11928a6`), before every step below. **Revision:** `24edd02775c02c43e18213b54cd3c2068e6f3718` (release 4.5, unchanged).
**Authority:** the owner, class (d), "switch to this new 200$" (lead's DECISIONS D1062-D1069).

## Why

From 23:11:13Z every coding round failed as "The coding service is busy". The live worker's log showed every token
count answering HTTP 400; one free count with the installed key, from a throwaway container of the live image, read
the API's own answer: `invalid_request_error` "Your credit balance is too low to access the Anthropic API"
(organization `1d7b6b97-d7bf-4abb-aba6-c7fdff9eafaf`). The app classes a failed count as BUSY, which hid the cause (a
product finding, carried to release 4.6). The owner placed a key of his funded organization
(`2dea8423-7e48-4cab-b5c9-88dde025a894`; a free count answered 200) and replaced the coder's source himself, keeping
the old key beside it. No key value was read, printed or copied by the session.

## What ran (each through `scripts/run-ruled-mutation.sh`, `RULED_ACT_MAX_SECS=9000`)

| # | step | time (UTC) | result |
|---|------|------------|--------|
| 1 | `preflight` | 23:40:50-23:41:01 | exit 0, "baseline recorded; no blocking problem" |
| 2 | remove `/etc/cpt-studio/anthropic-credentials.env` (root alpine, `rm` only) | 23:41:09-23:41:15 | exit 0; confirmed absent |
| 3 | `secrets` | 23:41:23-23:41:34 | exit 0, "coding credentials: anthropic created; speech credentials: elevenlabs present; values never left the helper" |
| 4 | free count with the installed copy (outside the door, read-only) | 23:41:41-23:41:45 | 200, organization `2dea8423-...` |
| 5 | `preflight` before app | 23:42:03-23:42:08 | exit 0 |
| 6 | `app`, release 4.5's arguments exactly (a same-revision re-run) | 23:42:16-23:45:13 | exit 0, "switched blue/green 9151 -> 9150: 303 availability samples, 0 not 200; 0 unknown outcome(s); 0 hold(s) standing" |
| 7 | `verify` | 23:46:07-23:46:12 | exit 0, "installed 24edd02775c0 verified; co-tenants and app.quillmd.com unchanged; billing off; TLS policy: 2 finding(s) (D27)" (pre-existing) |

## Declared against measured

| declared | measured |
|----------|----------|
| the coder copy: same path, 0400, 125 bytes, new time, equal to its new source; a count answers from `2dea8423-...` | 10150:10150 0400 125 bytes, 23:41:26Z; the installer checked it against its source; count 200 from `2dea8423-...` |
| a new web and worker of the SAME image `sha256:1b7dd6f3d916`, web on 127.0.0.1:9150 | web `e59516b726c2` on 9150 (started 23:42:33Z), worker `973ba69ea8d3` (23:42:43Z), both `sha256:1b7dd6f3d916` |
| every image unchanged | unchanged |
| the database: the baseline equal row for row, but for a member's own use meanwhile | the only differences between the readings of 23:39:39Z and 23:46:12Z (426 rows, `baseline_r45.sh`): one encounter failed -> processing, two provider runs, six audit events, one job - the retry a member posted at 23:43:07Z (web log) |
| the database container not restarted; memory.max 536870912, memory.swap.max 0 | as declared |
| the converter and the speech key's copy unchanged | as declared |
| no migration | none (same revision) |
| after: the web healthy, no 5xx; the rose note codes | `/health/` 200; 0 of 303 samples failed; the member's retry was counted (200) and sent (200) by the new worker at 23:45:20Z and its round is done |

The replaced pair's logs are kept by the installer under `/var/log/cpt-studio/containers/` (web 2,355 lines, worker
14): every retry up to 23:37:34Z refused at the count, then "CPT Studio worker stopped." at 23:42:37Z.

## Left

- The count's account refusals shown and held as what they are, not as "busy": release 4.6.
- The old key is kept as `/etc/cpt-studio-provider-sources/anthropic-old-empty-account.env`; its organization has no live use.
- Logs and readings (0600): `/home/claude/cpt-keyrot-20261217/` (act logs, both baselines, facts before and after,
  the free count); installer receipts under `/home/claude/cpt-studio-install-20261023/`.
