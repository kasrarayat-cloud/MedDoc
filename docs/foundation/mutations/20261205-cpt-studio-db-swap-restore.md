# Ruled mutation 2026-12-05 - restore cpt-studio-db's swap limit to its installed value (swap off), a third time

## Authority

Standing authority (build, prove, ship, record); the lead, session b2984a7a. A precondition of release 4.1's install
(its package's RUNBOOK-r41.md, "The swap limit": read first at item 8, the baseline; pre_app_r41.sh and, after app, the
installer's verify - cpt-studio/ops/install.py db_cgroup_problems - require the database's own cgroup to read
memory.swap.max 0 and memory.max 536870912, and release 4.1's act has no db phase). The same reading was restored on
2026-11-30 and 2026-12-02 by docs/foundation/mutations/20261130-cpt-studio-db-swap-restore.md and
20261202-cpt-studio-db-swap-restore.md (exactly this act); a host daemon-reload sets memory.swap.max back to max with no
restart, and the runbook makes that reading its own ruled act, never the install's declaration. This is that act.

## What happened

At release 4.1's item 8, before its baseline was read, `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max
/sys/fs/cgroup/memory.max` read at 2026-12-05T16:29:48Z: memory.swap.max max, memory.max 536870912. The container's own
configuration is unchanged: `docker inspect cpt-studio-db` reads HostConfig Memory 536870912 and MemorySwap 536870912
(512m/512m: swap off), image postgres:17.11-alpine@sha256:18cfe3ef5e6815560c98237d6216d1e5119702fb0f3894c8785dd58b8bbe5d73,
started 2026-11-26T06:48:03.550463829Z (no restart since; container id 1c5498b3aacc). The reset's cause is not in the
journal this user can read; a host daemon-reload resets this limit (the 2026-11-30 record). Nothing of release 4.1 is
installed: the web and the worker run release 4's image (sha256:8a763b1870b8, started 2026-12-02T22:50:01Z and
22:50:10Z), the converter release 4's (22:25:48Z).

## The act

Exactly the installer's own in-place update (cpt-studio/ops/install.py, the db phase's A3 step, tested in release 1 on a
throwaway container: no restart, no connection dropped), through the ruled-act door, as on 2026-11-30 and 2026-12-02:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261205-cpt-studio-db-swap-restore.md -- docker update --memory 512m --memory-swap 512m cpt-studio-db

## Pre-check (read-only, just before the act; any failure stops it)

Taking swap away must not push the database past 512 MiB (the installer's DB_PEAK_SHARE 0.8 x 512 MiB = 429,496,729
bytes). Read at 2026-12-05T16:30:42Z: memory.current 93,134,848 + memory.swap.current 95,961,088 = 189,095,936 bytes
now. Since the container started, memory.peak 448,663,552 and memory.swap.peak 112,332,800 (not necessarily at one
moment; their sum, 560,996,352, is an upper bound only possible while swap was allowed - with swap off the kernel
reclaims the page cache, counted in memory.peak, before anything else). Release 4.1's pre-reading (baseline_r41.sh,
read-only, 2026-12-05T16:30:42Z): jobs_active 0, jobs_code_active 0, runs_reserved_or_sending 0,
runs_unreconciled_unknown 0. Re-read just before the act: memory.current + memory.swap.current under 429,496,729 bytes,
and those four 0, else stop.

## Expected delta (declared before the act)

MUST change: `db_cgroup memory.swap.max` max -> 0 (read with `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max`).

MUST NOT change: `db_cgroup memory.max` 536870912; `docker inspect cpt-studio-db` State.StartedAt
2026-11-26T06:48:03.550463829Z (no restart), HostConfig Memory 536870912 and MemorySwap 536870912; the image above; every
clinical and table count of the pre-reading (2026-12-05T16:30:42Z: encounters 227, encounters_coded 138, users 12,
memberships 10, workspaces 3, categories 3, studio_migrations 29, reference_sources 2, reference_facts 34665); the web,
worker and converter containers (their StartedAt unchanged); cpt-studio-web healthy; no 5xx in the web's log in the 10
minutes after. The owner and every member were told to stay off CPT Studio from 16:30Z (release 4.1's item 5).

## Verification (read-only, right after)

memory.swap.max 0 and memory.max 536870912; StartedAt unchanged; `docker ps` shows cpt-studio-db Up and cpt-studio-web
healthy; the web's log has no 5xx since the act. Then release 4.1's item 8: the swap limit read again, then
baseline_r41.sh - its BEFORE numbers taken after this act, so the declared baseline holds memory.swap.max 0.

## Rollback

Reversible in place: `docker update --memory 512m --memory-swap -1 cpt-studio-db` sets swap back to unlimited (max), the
state before this act, again with no restart.
