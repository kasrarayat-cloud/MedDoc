# Ruled mutation 2026-12-22 - cpt-studio-db's no-swap limit in the form a daemon-reload does not lift

## Authority

Standing authority (build, prove, ship, record); the lead, session 6407a8c0. The owner's message of 2026-12-22T15:18Z: "yeah
i stall fixes as soon as you can dont wait for a long time already told ya never wait for fixing". A precondition of
release 5.2's install (R52-3, docs/foundation/rulings/2026-12-22-cpt-studio-release-5-2.md): that act has no db phase, and its
pre-app read requires this container's MemorySwap to be 536870913 and its cgroup to read memory.swap.max 0.

## What happened

The limit was put back at 2026-12-22T17:34:16Z (docs/foundation/mutations/20261222-cpt-studio-db-swap-restore.md) and has read
`max` again since about 18:33Z, when another website's installer on this host ran a daemon-reload. None of the six restores since
2026-11-30 lasted, that one among them, and the cause is now read in the runtime's own source: with memory + swap equal to
memory, runc 1.3.4 writes the limit (0) into the cgroup and leaves it out of the container's systemd unit
(vendor/github.com/opencontainers/cgroups/systemd/v2.go, `if swap != 0 { ... MemorySwapMax }`), so systemd puts the unit's own
value, no limit, back at the next reload. One byte more is in the unit as well, and the kernel counts swap in whole pages, so
the cgroup reads 0.

Shown on three idle test containers on this host, and read again at 2026-12-22T20:05:35Z in systemd's own files
(/run/systemd/transient/docker-<id>.scope.d/): the unit of the one started with the byte, and of the one updated to it in
place, holds `MemorySwapMax=1` (50-MemorySwapMax.conf) and their cgroups read memory.swap.max 0; the unit of the one started
with the equal numbers holds MemoryMax alone, and so do cpt-studio-db's and cpt-studio-web's.

Read-only at 2026-12-22T20:03:22Z: `docker inspect cpt-studio-db` HostConfig Memory 536870912, MemorySwap 536870912, started
2026-12-18T06:58:43.560974347Z; its cgroup memory.max 536870912, memory.swap.max max, memory.swap.current 6,615,040 - so some
of the database's memory stands in the host's swap file, which is not encrypted. Every document on CPT Studio is made up.
Release 5.1 serves (web, worker and converter on image sha256:2d926a577f33...); nothing of release 5.2 has run on live.

## The act

The installer's own in-place update (cpt-studio/ops/install.py, the db phase's A3 step: no restart, no connection dropped) in
release 5.2's form, through the ruled-act door:

    bash scripts/run-ruled-mutation.sh --declaration docs/foundation/mutations/20261222-cpt-studio-db-no-swap-one-byte.md -- docker update --memory 512m --memory-swap 536870913 cpt-studio-db

What it costs until release 5.2 is installed: release 5.1's own installer takes the equal number alone, so its verify or a
switch-back to release 5.0 would refuse the database container until the Rollback line below has been run.

## Pre-check (read-only, just before the act; any failure stops it)

Read at 2026-12-22T20:03:44Z: memory.current 164,192,256 + memory.swap.current 5,689,344 = 169,881,600 bytes, under the
installer's DB_PEAK_SHARE bound 0.8 x 512 MiB = 429,496,729 bytes, so the whole of it fits in memory. Read at 2026-12-22T20:03:41Z
(baseline_r51.sh, read-only): jobs_active 0, jobs_code_active 0, runs_reserved_or_sending 0. Re-read just before the act:
memory.current + memory.swap.current under 429,496,729 bytes, and the three counts 0, else stop.

## Expected delta (declared before the act)

MUST change: `memory.swap.max` max -> 0 (read with `docker exec cpt-studio-db cat /sys/fs/cgroup/memory.swap.max`); HostConfig
MemorySwap 536870912 -> 536870913; the container's systemd unit gains 50-MemorySwapMax.conf with `MemorySwapMax=1`.

MUST NOT change: `memory.max` 536870912; State.StartedAt 2026-12-18T06:58:43.560974347Z (no restart), HostConfig Memory
536870912; the image postgres:17.11-alpine; every count of the reading at 2026-12-22T20:03:41Z (encounters 245,
encounters_coded 156, studio_codinground 196, decisions 63, users 23, memberships 21, workspaces 10, categories 7,
studio_migrations 32, reference_sources 10, reference_facts 81792), give or take only what the members' own use adds; the
web, worker and converter containers (StartedAt 2026-12-22T18:12:06.959925593Z, 18:12:16.658977344Z and 18:11:06.824300225Z);
cpt-studio-web healthy; no 5xx in the web's log in the 10 minutes after.

May change, and is not a finding: memory.swap.current. The limit stops new pages from going to swap; the pages already there
come back as they are used, or go when the container is next restarted.

## Verification (read-only, right after, and again after the host's next daemon-reload)

memory.swap.max 0 and memory.max 536870912; MemorySwap 536870913; `MemorySwapMax=1` in the unit; StartedAt unchanged;
cpt-studio-web healthy; the counts above.
After the next daemon-reload on this host: memory.swap.max still 0.

## Rollback

In place, with no restart: `docker update --memory 512m --memory-swap 512m cpt-studio-db` gives back the equal number, which is
what release 5.1's installer takes.
