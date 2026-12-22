# Ruled mutation 2026-12-22 - restore cpt-studio-db's swap limit to its installed value (swap off), a sixth time

## Authority

Standing authority (build, prove, ship, record); the lead, session 6407a8c0. A precondition of release 5.1's install
(its package's RUNBOOK-r51.md, "The swap limit": judged in every reading; pre_app_r51.sh and, after app, the installer's
verify - cpt-studio/ops/install.py db_cgroup_problems - require the database's own cgroup to read memory.swap.max 0 and
memory.max 536870912, and release 5.1's act has no db phase). The same reading was restored on 2026-11-30, 2026-12-02,
2026-12-05, 2026-12-11 and 2026-12-17 by docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md,
20261202-cpt-studio-db-swap-restore.md, 20261205-cpt-studio-db-swap-restore.md, 20261211-cpt-studio-db-swap-restore.md
and 20261217-cpt-studio-db-swap-restore.md (exactly this act); a host daemon-reload sets memory.swap.max back to max with
no restart, and the runbook makes that reading its own ruled act, never the install's declaration. This is that act.

## What happened

Release 5.1's revision is e39a44bbe97e633dd1a12aa2467c91084ba92ea0; its item 8's reading at 2026-12-22T16:20:11Z read
`db_cgroup memory.swap.max 0`. The lead's comparison at 2026-12-22T17:30:48Z read max, and so did the lead's read-only
baseline at 2026-12-22T17:32:30Z (baseline_r51.sh, exit 5, SWAP RESET). The cause was seen this time: the host's
/run/systemd/generator folders were made again at 2026-12-22T17:30:40Z, right after the installer of another website on
this host (`bash arkas-motors.sh`, run as root from 17:30:24Z) wrote its nine unit files, arkas-*, into
/etc/systemd/system (17:30:38Z and 17:30:39Z) - a daemon-reload, and none of the lead's doing. Read again at 2026-12-22T17:33:20Z with
`docker exec cpt-studio-db cat /sys/fs/cgroup/<file>`: memory.swap.max max, memory.max 536870912. The container's own
configuration is unchanged: `docker inspect cpt-studio-db` reads HostConfig Memory 536870912 and MemorySwap 536870912
(512m/512m: swap off), image postgres:17.11-alpine (sha256:1bea307dfb3e...), started 2026-12-18T06:58:43.560974347Z (the host's own restart of
that day) - so the reset came from the daemon-reload, not a restart. Release 5.0 serves (web, worker and converter on
image sha256:ff80826c4758...); nothing of release 5.1 has run on live.

## The act

Exactly the installer's own in-place update (cpt-studio/ops/install.py, the db phase's A3 step, tested in release 1 on a
throwaway container: no restart, no connection dropped), through the ruled-act door, as the five times before:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261222-cpt-studio-db-swap-restore.md -- docker update --memory 512m --memory-swap 512m cpt-studio-db

## Pre-check (read-only, just before the act; any failure stops it)

Read at 2026-12-22T17:33:20Z: memory.current 216,539,136 + memory.swap.current 0 = 216,539,136 bytes, under
the installer's DB_PEAK_SHARE bound 0.8 x 512 MiB = 429,496,729 bytes. Nothing of the database is in swap, so taking swap
away brings nothing back into memory. Read at 2026-12-22T17:32:30Z (baseline_r51.sh, read-only): jobs_active 0,
jobs_code_active 0, runs_reserved_or_sending 0. Re-read just before the act: memory.current + memory.swap.current under
429,496,729 bytes, and jobs_active, jobs_code_active and runs_reserved_or_sending 0, else stop.

Recorded, not a gate: since the container started, memory.peak 258,727,936 and memory.swap.peak 0 bytes.

## Expected delta (declared before the act)

MUST change: `db_cgroup memory.swap.max` max -> 0 (read with `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max`).

MUST NOT change: `db_cgroup memory.max` 536870912; `docker inspect cpt-studio-db` State.StartedAt
2026-12-18T06:58:43.560974347Z (no restart), HostConfig Memory 536870912 and MemorySwap 536870912; the image
postgres:17.11-alpine; every clinical and table count of the reading at 2026-12-22T17:32:30Z (encounters 245,
encounters_coded 156, studio_codinground 196, decisions 63, users 23, memberships 21, workspaces 10,
categories 7, studio_migrations 32, reference_sources 10, reference_facts 81792), give or take only what the
members' own use adds - the owner was told at 2026-12-22T15:30:13Z to stay off from 2026-12-22T16:20Z, and two documents were
uploaded and coded all the same at 17:02Z; the web, worker and converter containers (StartedAt 2026-12-22T11:24:08.003551368Z,
2026-12-22T11:24:18.68015198Z and 2026-12-22T11:23:12.083054732Z, unchanged); cpt-studio-web healthy; no 5xx in the
web's log in the 10 minutes after.

## Verification (read-only, right after)

memory.swap.max 0 and memory.max 536870912; StartedAt unchanged; `docker ps` shows cpt-studio-db Up and cpt-studio-web
healthy; the web's log has no 5xx since the act; the counts above. Then release 5.1's item 8 reads the baseline again
under its own declaration, because the two documents moved it.

## Rollback

Reversible in place: `docker update --memory 512m --memory-swap -1 cpt-studio-db` sets swap back to unlimited (max), the
state before this act, again with no restart.
