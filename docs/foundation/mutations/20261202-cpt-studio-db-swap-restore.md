# Ruled mutation 2026-12-02 - restore cpt-studio-db's swap limit to its installed value (swap off), again

## Authority

Standing authority (build, prove, ship, record); the lead, session 799ffbc5. A precondition of release 3.2's install
(docs/foundation/mutations/20261202-cpt-studio-release-3-2-install.md, merged 78a1073e): its pre_app_r32.sh, and after
app the installer's verify (cpt-studio/ops/install.py db_cgroup_problems), require the database's own cgroup to read
memory.swap.max 0 and memory.max 536870912, and release 3.2's act has no db phase. The same reading was restored on
2026-11-30 by docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md (exactly this act); release 2's
declaration records that a host daemon-reload sets memory.swap.max back to max and that such a reading is decided under
a new declaration. This is that declaration.

## What happened

Release 3.2's act ran preflight, key-copy, secrets, image and converter (each exit 0), then pre_app_r32.sh at
2026-12-02T14:09:54Z stopped before app: "PRE-APP STOP: the database's cgroup reads memory.swap.max max and memory.max
536870912". Read again at 2026-12-02T14:11Z with `docker exec cpt-studio-db cat /sys/fs/cgroup/<file>`: memory.swap.max
max, memory.max 536870912. The container's own configuration is unchanged: `docker inspect cpt-studio-db` reads
HostConfig Memory 536870912 and MemorySwap 536870912 (512m/512m: swap off), started 2026-11-26T06:48:03.550463829Z. The
reset's cause is not in the journal this user can read; a host daemon-reload resets this limit (20261130's record).
Nothing of release 3.2 has switched: the web and the worker run release 3's image; the converter runs release 3.2's.

## The act

Exactly the installer's own in-place update (cpt-studio/ops/install.py, the db phase's A3 step, tested in release 1 on a
throwaway container: no restart, no connection dropped), through the ruled-act door, as on 2026-11-30:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261202-cpt-studio-db-swap-restore.md -- docker update --memory 512m --memory-swap 512m cpt-studio-db

## Pre-check (read-only, just before the act; any failure stops it)

The database's memory and swap together are far under the limit, so taking swap away cannot push it past 512 MiB (the
installer's DB_PEAK_SHARE 0.8 x 512 MiB = 429,496,729 bytes). Read at 2026-12-02T14:11Z: memory.current 167,972,864 +
memory.swap.current 8,404,992 = 176,377,856 bytes now; memory.peak 448,663,552 + memory.swap.peak 9,089,024 =
457,752,576 bytes since the container started (under its 536,870,912-byte limit). Re-read just before the act:
memory.current + memory.swap.current must be under 429,496,729 bytes, and jobs_active, jobs_code_active and
runs_reserved_or_sending 0 (pre_app_r32.sh's baseline reading at 14:09:54Z read all three 0), else stop.

## Expected delta (declared before the act)

MUST change: `db_cgroup memory.swap.max` max -> 0 (read with `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max`).

MUST NOT change: `db_cgroup memory.max` 536870912; `docker inspect cpt-studio-db` State.StartedAt
2026-11-26T06:48:03.550463829Z (no restart), HostConfig Memory 536870912 and MemorySwap 536870912; the image
postgres:17.11-alpine; every clinical and table count of release 3.2's declared baseline (read 2026-12-02T13:11:31Z:
encounters 105, encounters_coded 16, studio_codinground 16, studio_codedecision 20, studio_exportartifact 15), give or
take only what doctors' own use adds; the web, worker and converter containers (their StartedAt unchanged);
cpt-studio-web healthy; no 5xx in the web's log in the 10 minutes after.

## Verification (read-only, right after)

memory.swap.max 0 and memory.max 536870912; StartedAt unchanged; `docker ps` shows cpt-studio-db Up and cpt-studio-web
healthy; the web's log has no 5xx since the act. Then release 3.2's act resumes under its own declaration: preflight and
pre_app_r32.sh again under a new TAG (RUNBOOK-r32.md, After a PRE-APP STOP: the stop was a precondition, not a baseline
difference, a pending migration or the key), then app.

## Rollback

Reversible in place: `docker update --memory 512m --memory-swap -1 cpt-studio-db` sets swap back to unlimited (max), the
state before this act, again with no restart.
