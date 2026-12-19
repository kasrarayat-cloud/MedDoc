# Ruled act: rotate CPT Studio's coder key to the owner's funded Anthropic account — 2026-12-17

**Authority.** The owner, 2026-12-17 (lead's DECISIONS D1062-D1067), class (d), his words: "switch to this new 200$".
The live coder's Anthropic organization (1d7b6b97-d7bf-4abb-aba6-c7fdff9eafaf) answers every call with HTTP 400
"Your credit balance is too low" since 23:11:13Z, so every coding round fails as "busy" (the rose note's answered
round, seven times). He placed a key of his funded organization (2dea8423-7e48-4cab-b5c9-88dde025a894; one free
count answered 200 at 23:31:55Z) and replaced the coder's source himself (23:36Z):
`/etc/cpt-studio-provider-sources/anthropic.env` now holds the new key; the old one is kept beside it as
`anthropic-old-empty-account.env`. No key value is read, printed or copied by the session.

**The documented path** (`cpt-studio/ops/INSTALL.md`, "Rotating the coder's key", at the live revision): remove the
installed copy by hand (root), run `secrets`, then `app` with the same modes; the running worker's mount holds the
file it was started with.

## What runs, in order, each through `scripts/run-ruled-mutation.sh` from this act checkout

Revision `24edd02775c02c43e18213b54cd3c2068e6f3718` (release 4.5, live since 2026-12-17 10:32:27Z; this checkout's
`cpt-studio/`, the door, `scripts/lib` and `scripts/check-cotenants.sh` equal it); receipts
`/home/claude/cpt-studio-install-20261023`; door ceiling `RULED_ACT_MAX_SECS=9000`.

1. `preflight` (read-only).
2. Remove the installed copy: `docker run --rm --network none -v /etc/cpt-studio:/c alpine:3 rm /c/anthropic-credentials.env`
   (nothing read).
3. `secrets`: the installer copies the new source, unread, byte for byte, to
   `/etc/cpt-studio/anthropic-credentials.env` (10150:10150 0400) and reads it back; the speech key's copy is already
   equal to its source and stays.
4. Outside the door, read-only: one free token count with the installed copy, from a throwaway container of the live
   image (the file bound read-only by path; the app's own loader) — must answer 200 from organization
   2dea8423-7e48-4cab-b5c9-88dde025a894. If it does not, stop here: nothing else changes.
5. `preflight` again (read-only), before app.
6. `app` with release 4.5's app arguments exactly: `--coding-mode live --authorization-ref
   docs/foundation/rulings/2026-10-23-cpt-studio-gi.md --speech-mode live --speech-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --note-mode live --note-authorization-ref
   docs/foundation/rulings/2026-12-06-dictation-studio-live.md --billing off` — a same-revision re-run: a new pair of
   the same image starts on the other port (9150), takes the traffic under the installer's availability gate, and the
   old pair (9151) stops.
7. `verify` (read-only).

## The expected delta — nothing else may change

- `/etc/cpt-studio/anthropic-credentials.env`: same path, 0400, 125 bytes, a new modification time, equal to its new
  source; a free count with it answers from organization 2dea8423-7e48-4cab-b5c9-88dde025a894.
- The app pair: new web and worker containers of the SAME image `sha256:1b7dd6f3d916` (cpt-studio:24edd02775c0),
  the web on 127.0.0.1:9150 (before: web 14d139cf4998 on 9151, worker 04e3772999a6, both started 10:32Z); the
  installer's own receipts for these phases.
- Must NOT change: every image; the database (the read-only baseline of 23:39:39Z, 426 rows by
  `/home/claude/cpt-r45-20261216/release/baseline_r45.sh`, read again after: equal row for row, but for rows a member's
  own use writes meanwhile - a retry writes a round and its audit rows, judged by their times); the database container
  (not restarted; memory.max 536870912 and memory.swap.max 0 as now); the converter; the speech key's copy (0400,
  71 bytes, 2026-12-07 12:34:49) and every other file in `/etc/cpt-studio`; migrations (none: same revision).
- After: the web healthy, no 5xx; the owner presses Retry on the rose note and it codes.

## If it goes wrong

`app` refuses before the switch when its gate fails, and the old pair keeps serving (with the old, unfunded key: the
same state as before the act). A failed switch is the installer's own `switch-back` to the 9151 pair. The removed and
re-copied key file needs no undo: its source is the owner's, kept as he placed it.
