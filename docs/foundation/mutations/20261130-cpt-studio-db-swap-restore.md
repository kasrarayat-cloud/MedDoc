# Ruled mutation 2026-11-30 - restore cpt-studio-db's swap limit to its installed value (swap off)

## Authority

Standing authority (build, prove, ship, record); the lead, session 799ffbc5. A precondition of release 3's install
(docs/foundation/mutations/20261130-cpt-studio-release-3-install.md): its pre_app_r3.sh, and after app the installer's
verify (cpt-studio/ops/install.py db_cgroup_problems), require the database's own cgroup to read memory.swap.max 0 and
memory.max 536870912, and release 3's act has no db phase. Release 2's declaration (its lines 1451 and 1577) records that a
host daemon-reload sets memory.swap.max back to max and that such a reading is decided under a new declaration, as in
release 1 (its db phase's in-place update, DECISIONS D420's rehearsal notes). This is that declaration.

## What happened

The owner-ordered removal of VoiceAssist from this host (DECISIONS D482, the owner's script, 2026-11-30T15:12:33Z to
15:18:32Z) ran `systemctl daemon-reload` after deleting VoiceAssist's units. The baseline read at 2026-11-30T17:40:29Z
(/home/claude/cpt-r3-20261126/release/declared-baseline-20261130.txt) then shows `db_cgroup memory.swap.max max` and
`db_cgroup memory.max 536870912`. The container's own configuration is unchanged: `docker inspect cpt-studio-db` reads
HostConfig Memory 536870912 and MemorySwap 536870912 (512m/512m: swap off), started 2026-11-26T06:48:03.550463829Z.

## The act

Exactly the installer's own in-place update (cpt-studio/ops/install.py:4233, the db phase's A3 step, tested in release 1
on a throwaway container: no restart, no connection dropped), through the ruled-act door:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md -- docker update --memory 512m --memory-swap 512m cpt-studio-db

## Pre-check (read-only, just before the act; any failure stops it)

The database's memory and swap together are far under the limit, so taking swap away cannot push it past 512 MiB (the
installer's DB_PEAK_SHARE 0.8 x 512 MiB = 429,496,729 bytes). Read at 2026-11-30T17:58Z with `docker exec cpt-studio-db
cat /sys/fs/cgroup/<file>`: memory.current 67,252,224 + memory.swap.current 6,193,152 = 73,445,376 bytes now;
memory.peak 91,291,648 + memory.swap.peak 8,060,928 = 99,352,576 bytes since the container started. Re-read just before
the act: memory.current + memory.swap.current must be under 429,496,729 bytes, and jobs_active, jobs_code_active and
runs_reserved_or_sending 0 (baseline_r3.sh), else stop.

## Expected delta (declared before the act)

MUST change: `db_cgroup memory.swap.max` max -> 0 (read with `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max`).

MUST NOT change: `db_cgroup memory.max` 536870912; `docker inspect cpt-studio-db` State.StartedAt
2026-11-26T06:48:03.550463829Z (no restart), HostConfig Memory 536870912 and MemorySwap 536870912; the image
postgres:17.11-alpine; every clinical and table count in baseline_r3.sh (encounters, documents, codes, users, workspaces,
memberships, sessions as read at 17:40:29Z, give or take only what doctors' own use adds); the web, worker and converter
containers (their StartedAt unchanged); cpt-studio-web healthy; no 5xx in the web's log in the 10 minutes after.

## Verification (read-only, right after)

memory.swap.max 0 and memory.max 536870912; StartedAt unchanged; `docker ps` shows cpt-studio-db Up and cpt-studio-web
healthy; the web's log has no 5xx since the act; baseline_r3.sh re-read for release 3's item 9 (its db_cgroup rows then
0 and 536870912, every other row as at 17:40:29Z but for doctors' own use).

## Rollback

Reversible in place: `docker update --memory 512m --memory-swap -1 cpt-studio-db` sets swap back to unlimited (max), the
state before this act, again with no restart.
