# Ruled mutation 2026-12-17 - restore cpt-studio-db's swap limit to its installed value (swap off), a fifth time

## Authority

Standing authority (build, prove, ship, record); the lead, session b2984a7a. A precondition of release 4.5's install
(its package's RUNBOOK-r45.md, "The swap limit": read first at item 8, the baseline; pre_app_r45.sh and, after app, the
installer's verify - cpt-studio/ops/install.py db_cgroup_problems - require the database's own cgroup to read
memory.swap.max 0 and memory.max 536870912, and release 4.5's act has no db phase). The same reading was restored on
2026-11-30, 2026-12-02, 2026-12-05 and 2026-12-11 by docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md,
20261202-cpt-studio-db-swap-restore.md, 20261205-cpt-studio-db-swap-restore.md and
20261211-cpt-studio-db-swap-restore.md (exactly this act); a host daemon-reload sets memory.swap.max back to max with no
restart, and the runbook makes that reading its own ruled act, never the install's declaration. This is that act.

## What happened

Release 4.5's revision is 24edd02775c02c43e18213b54cd3c2068e6f3718; the lead's read-only baseline before the owner was
told (baseline_r45.sh, 2026-12-17T05:35:49Z) read `db_cgroup memory.swap.max max` beside `db_cgroup memory.max
536870912`, and so did the lead's read-only baseline at 2026-12-17T09:10:56Z. Read again at 2026-12-17T09:10:47Z with
`docker exec cpt-studio-db cat /sys/fs/cgroup/<file>`: memory.swap.max max, memory.max 536870912. The container's own
configuration is unchanged: `docker inspect cpt-studio-db` reads HostConfig Memory 536870912 and MemorySwap 536870912
(512m/512m: swap off), image postgres:17.11-alpine (sha256:1bea307dfb3e...), started 2026-11-26T06:48:03.550463829Z -
the same start as on 2026-12-11, so the reset came from a daemon-reload, not a restart. Release 4.4 serves (web, worker
and converter on image sha256:2fa1fba526a0...); nothing of release 4.5 has run on live.

## The act

Exactly the installer's own in-place update (cpt-studio/ops/install.py, the db phase's A3 step, tested in release 1 on a
throwaway container: no restart, no connection dropped), through the ruled-act door, as on 2026-11-30, 2026-12-02,
2026-12-05 and 2026-12-11:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261217-cpt-studio-db-swap-restore.md -- docker update --memory 512m --memory-swap 512m cpt-studio-db

## Pre-check (read-only, just before the act; any failure stops it)

Read at 2026-12-17T09:10:47Z: memory.current 94,076,928 + memory.swap.current 97,783,808 = 191,860,736 bytes, under
the installer's DB_PEAK_SHARE bound 0.8 x 512 MiB = 429,496,729 bytes - so taking swap away brings about 98 MB back into
memory and stays far under the 536,870,912-byte limit. Read at 2026-12-17T09:10:56Z (baseline_r45.sh, read-only):
jobs_active 0, jobs_code_active 0, runs_reserved_or_sending 0. Re-read just before the act: memory.current +
memory.swap.current under 429,496,729 bytes, and jobs_active, jobs_code_active and runs_reserved_or_sending 0, else stop.

Recorded, not a gate (the template's own pre-check has none on it): since the container started, memory.peak
448,663,552 + memory.swap.peak 157,339,648 = 606,003,200 bytes, above the 536,870,912-byte limit - the same two peaks
2026-12-11's declaration recorded, so no new peak since. With swap off, a repeat of that peak relies on the kernel
reclaiming the container's page cache before anything else. Swap off is the installed value (512m/512m) that release
4.5's verify requires; this act restores it, it does not choose it.

## Expected delta (declared before the act)

MUST change: `db_cgroup memory.swap.max` max -> 0 (read with `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max`).

MUST NOT change: `db_cgroup memory.max` 536870912; `docker inspect cpt-studio-db` State.StartedAt
2026-11-26T06:48:03.550463829Z (no restart), HostConfig Memory 536870912 and MemorySwap 536870912; the image
postgres:17.11-alpine; every clinical and table count of the reading at 2026-12-17T09:10:56Z (encounters 232,
encounters_coded 143, studio_codinground 164, studio_codedecision 30, studio_exportartifact 20, users 17, memberships 15,
workspaces 6, categories 5), give or take only what doctors' own use adds - the owner was told to stay off from
2026-12-17T09:15Z; the web, worker and converter containers (StartedAt 2026-12-15T02:02:36.513400143Z,
2026-12-15T02:02:46.386393556Z and 2026-12-15T02:01:33.853801197Z, unchanged); cpt-studio-web healthy; no 5xx in the
web's log in the 10 minutes after.

## Verification (read-only, right after)

memory.swap.max 0 and memory.max 536870912; StartedAt unchanged; `docker ps` shows cpt-studio-db Up and cpt-studio-web
healthy; the web's log has no 5xx since the act; the counts above. Then release 4.5's item 8 reads the baseline under its
own declaration (RUNBOOK-r45.md "The swap limit": read again at item 8 and at the window's start).

## Rollback

Reversible in place: `docker update --memory 512m --memory-swap -1 cpt-studio-db` sets swap back to unlimited (max), the
state before this act, again with no restart.
