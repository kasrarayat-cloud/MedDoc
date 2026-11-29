#!/usr/bin/env bash
# route-chroot.sh - F-5: THE PRODUCTION ROOT ROUTE, against a scratch root. steps.sh's
# root_route_exec with act.sh's production arguments (alpine:3, --security-opt apparmor=unconfined,
# -v <root>:/host, chroot /host /bin/sh -c), two of them substituted and nothing else: the root is a
# throwaway docker volume holding an alpine userland instead of "/", and --pid=host is left out (no
# test step may see the host's processes). Nothing here touches the live host.
#   1. real steps: root/stage.sh takes a tar on stdin into <root>/var/www/quillmd-front/releases/<x>,
#      root/list.sh reads it back; each container is gone afterwards (docker ps -a lists no such name)
#   2. a step that outruns its bound (sleep 8, then write a marker; bounded 2 s): stopped, removed,
#      confirmed gone - and 12 s later the marker does not exist: no part of the step ran later
#   3. the same for a step stopped by a signal (a TERM to the shell waiting on it: steps.sh stop_step)
#   4. a `docker ps` that cannot answer is NOT read as "gone" (a docker shim whose ps fails)
#   5. the UPDATE act's root steps, the scratch root laid out as after the first act: root/stage-update.sh
#      stages a new release while current stays; root/swap-from.sh swaps current, says "unchanged" when
#      asked again, swaps back, and refuses a third state; stage-update.sh refuses a wrong <prev>, a new
#      release that is the current one, and a host without quillfront, and moves an earlier attempt's
#      release aside into attic/<ts>-update/; every container gone
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
echo "── the production root route (docker create + start -a, chroot) against a scratch root"
command -v docker >/dev/null || { no "docker is needed"; exit 1; }
REAL_DOCKER="$(command -v docker)"
RUN="$(new_scratch route-chroot)"
VOL="qf-chroot-root-$$"
cleanup() { timeout 30 docker ps -a --format '{{.Names}}' | grep -E "^qf-chroot-$$-" | while read -r n; do timeout 30 docker rm -f "$n" >/dev/null 2>&1; done; timeout 30 docker volume rm -f "$VOL" >/dev/null 2>&1; }
trap cleanup EXIT
# act.sh's production route, read from act.sh itself so this test cannot drift from it
expect "act.sh's production route is the one this test substitutes into" bash -c "
  grep -qxF '  ROUTE_IMAGE=alpine:3' '$DEPLOY_DIR/act.sh' &&
  grep -qxF '  ROUTE_ARGS=(--pid=host --security-opt apparmor=unconfined -v /:/host)' '$DEPLOY_DIR/act.sh' &&
  grep -qxF '  ROUTE_ENTRY=(chroot /host /bin/sh -c)' '$DEPLOY_DIR/act.sh'"
timeout 30 docker volume create --label quillmd-front-test=1 "$VOL" >/dev/null || { no "a scratch volume"; exit 1; }
timeout 120 docker run --rm --pull=never --network none -v "$VOL:/r" alpine:3 sh -c \
  'cd / && tar -cf - bin sbin lib usr etc | tar -xf - -C /r && mkdir -p /r/tmp /r/var/www /r/proc /r/dev && echo ROOT-READY' | grep -q ROOT-READY \
  || { no "the scratch root (an alpine userland on $VOL)"; exit 1; }
in_root() { timeout 30 docker run --rm --pull=never --network none -v "$VOL:/r:ro" alpine:3 sh -c "$1"; }

. "$DEPLOY_DIR/steps.sh"
say() { echo "      $*"; }
PHASE=test; STEPDIR="$RUN/steps"; mkdir -p "$STEPDIR"
ROUTE_IMAGE=alpine:3
ROUTE_ARGS=(--security-opt apparmor=unconfined -v "$VOL:/host")
ROUTE_ENTRY=(chroot /host /bin/sh -c)
BOUND[slow-test]=2; BOUND[slow-long]=60
gone() { [ -z "$(docker ps -a --filter "name=^/$1\$" --format '{{.Names}}')" ]; }
script_of() { cat "$DEPLOY_DIR/root/lib.sh" "$DEPLOY_DIR/root/$1"; }

echo "  · 1. real steps through the route"
mkdir -p "$RUN/site/fonts" && printf '<!doctype html><p>x</p>\n' > "$RUN/site/index.html" && printf 'body{}\n' > "$RUN/site/site.css" \
  && printf 'wOF2' > "$RUN/site/fonts/a.woff2" && tar -C "$RUN/site" --owner=0 --group=0 --numeric-owner -cf "$RUN/site.tar" .
N1="qf-chroot-$$-1-stage"
root_route_exec "$N1" root-stage "$RUN/site.tar" "$(script_of stage.sh)" qf-stage abcdef012345 20261129T000000Z
printf '%s\n' "$BG_OUT" | sed 's/^/      | /' | head -n 12
expect "1: stage.sh ran in the chroot and listed the release (exit 0, STAGE-LISTED)" test "$BG_RC" -eq 0 -a -n "$(printf '%s\n' "$BG_OUT" | grep -x STAGE-LISTED)"
expect "1: the files are root-owned, 755/644, in the scratch root" \
  test "$(in_root 'find /r/var/www/quillmd-front/releases/abcdef012345 \( -type d ! -perm 755 \) -o \( -type f ! -perm 644 \) -o ! -user root | wc -l')" = 0
expect "1: its container is gone (ROUTE_GONE, and docker ps -a lists no such name)" test "$ROUTE_GONE" = 1 -a -n "$(gone "$N1" && echo y)"
N2="qf-chroot-$$-2-list"
root_route_exec "$N2" ro /dev/null "$(script_of list.sh)" qf-list abcdef012345
expect "1: list.sh read it back through the route (LIST-DONE, 3 files)" \
  test "$(printf '%s\n' "$BG_OUT" | grep -c '^F ')" = 3 -a -n "$(printf '%s\n' "$BG_OUT" | grep -x LIST-DONE)"
expect "1: that container is gone too" gone "$N2"

echo "  · 2. a step that outruns its bound"
N3="qf-chroot-$$-3-slow"
T0=$(date +%s)
root_route_exec "$N3" slow-test /dev/null 'sleep 8; mkdir -p /var/www/late; touch /var/www/late/marker-bound' qf-slow
T1=$(date +%s)
expect "2: the step was stopped at its bound (timeout's 124 or 137), after $(( T1 - T0 ))s" test "$BG_RC" -eq 124 -o "$BG_RC" -eq 137
expect "2: its container was removed and confirmed gone" test "$ROUTE_GONE" = 1 -a -n "$(gone "$N3" && echo y)"
sleep 12
expect "2: 12 s later, no part of the step ran: the marker does not exist" not in_root 'test -e /r/var/www/late/marker-bound'

echo "  · 3. a step stopped by a signal"
N4="qf-chroot-$$-4-signal"
( trap 'stop_step; echo "STOP-PROBLEM=${STOP_PROBLEM:-none}" > "$RUN/stop.txt"; exit 7' TERM
  root_route_exec "$N4" slow-long /dev/null 'sleep 8; mkdir -p /var/www/late; touch /var/www/late/marker-signal' qf-signal ) &
SUB=$!
for i in $(seq 1 50); do [ -n "$(docker ps --filter "name=^/$N4\$" --filter status=running --format '{{.Names}}')" ] && break; sleep 0.2; done
kill -TERM "$SUB"; wait "$SUB"; SRC=$?
expect "3: the shell waiting on the step took the TERM at once (its trap ran: exit 7)" test "$SRC" -eq 7
expect "3: stop_step stopped the step and confirmed its container gone" test "$(cat "$RUN/stop.txt" 2>/dev/null)" = "STOP-PROBLEM=none" -a -n "$(gone "$N4" && echo y)"
sleep 12
expect "3: 12 s later, no part of the step ran: the marker does not exist" not in_root 'test -e /r/var/www/late/marker-signal'

echo "  · 4. a docker ps that cannot answer is not \"gone\""
mkdir -p "$RUN/shim"
printf '#!/bin/sh\ncase "$1" in ps) echo "test shim: docker ps fails" >&2; exit 1 ;; esac\nexec %s "$@"\n' "$REAL_DOCKER" > "$RUN/shim/docker"
chmod +x "$RUN/shim/docker"
N5="qf-chroot-$$-5-blind"
PATH="$RUN/shim:$PATH" root_route_exec "$N5" ro /dev/null 'echo hello' qf-blind
expect "4: the step itself ran (hello)" test -n "$(printf '%s\n' "$BG_OUT" | grep -x hello)"
expect "4: with docker ps failing, the route did NOT report the container gone (ROUTE_GONE=0)" test "$ROUTE_GONE" = 0
echo "  · 5. the update act's root steps (stage-update.sh, swap-from.sh) through the same route"
# the scratch root made to look like the host after the first act: quillfront's file and link, current -> releases/abcdef012345
in_root_rw() { timeout 30 docker run --rm --pull=never --network none -v "$VOL:/r" alpine:3 sh -c "$1"; }
in_root_rw 'mkdir -p /r/etc/nginx/sites-available /r/etc/nginx/sites-enabled && echo "# test quillfront" > /r/etc/nginx/sites-available/quillfront &&
  ln -s /etc/nginx/sites-available/quillfront /r/etc/nginx/sites-enabled/quillfront && ln -s releases/abcdef012345 /r/var/www/quillmd-front/current &&
  mkdir -p /r/var/www/quillmd-front/attic && echo SET' | grep -q SET || no "5: set the scratch root up as after the first act"
cur_of() { in_root 'readlink /r/var/www/quillmd-front/current'; }
printf '<!doctype html><p>update</p>\n' > "$RUN/site/index.html" && tar -C "$RUN/site" --owner=0 --group=0 --numeric-owner -cf "$RUN/site2.tar" .
N6="qf-chroot-$$-6-stage-update"
root_route_exec "$N6" root-stage "$RUN/site2.tar" "$(script_of stage-update.sh)" qf-stage-update 0123456789ab abcdef012345 20261129T000001Z
printf '%s\n' "$BG_OUT" | grep -vE '^(F|D) ' | sed 's/^/      | /' | head -n 8
expect "5: stage-update.sh staged releases/0123456789ab (exit 0, STAGE-LISTED) and said current is unchanged" \
  test "$BG_RC" -eq 0 -a -n "$(printf '%s\n' "$BG_OUT" | grep -x STAGE-LISTED)" -a -n "$(printf '%s\n' "$BG_OUT" | grep '^CURRENT releases/abcdef012345 (unchanged')"
expect "5: the new release is root-owned, 755/644, in the scratch root" \
  test "$(in_root 'find /r/var/www/quillmd-front/releases/0123456789ab \( -type d ! -perm 755 \) -o \( -type f ! -perm 644 \) -o ! -user root | wc -l')" = 0
expect "5: current still -> releases/abcdef012345, and the stage container is gone" test "$(cur_of)" = "releases/abcdef012345" -a -n "$(gone "$N6" && echo y)"
N7="qf-chroot-$$-7-swap"
root_route_exec "$N7" root-swap /dev/null "$(script_of swap-from.sh)" qf-swap abcdef012345 0123456789ab
expect "5: swap-from.sh swapped current to releases/0123456789ab (SWAP-OK, read back)" \
  test "$BG_RC" -eq 0 -a -n "$(printf '%s\n' "$BG_OUT" | grep '^SWAP-OK current -> releases/0123456789ab (was releases/abcdef012345)')" -a "$(cur_of)" = "releases/0123456789ab"
expect "5: its container is gone" gone "$N7"
root_route_exec "qf-chroot-$$-8-swap-again" root-swap /dev/null "$(script_of swap-from.sh)" qf-swap abcdef012345 0123456789ab
expect "5: the same swap again: SWAP-OK (unchanged), nothing written" test "$BG_RC" -eq 0 -a -n "$(printf '%s\n' "$BG_OUT" | grep '^SWAP-OK current -> releases/0123456789ab (unchanged)')"
root_route_exec "qf-chroot-$$-9-swap-back" root-swap /dev/null "$(script_of swap-from.sh)" qf-swap-back 0123456789ab abcdef012345
expect "5: the swap back: current -> releases/abcdef012345, releases/0123456789ab kept" \
  test "$BG_RC" -eq 0 -a "$(cur_of)" = "releases/abcdef012345" -a -n "$(in_root 'test -d /r/var/www/quillmd-front/releases/0123456789ab && echo y')"
in_root_rw 'mkdir -m 755 /r/var/www/quillmd-front/releases/fedcba987654 && ln -s releases/fedcba987654 /r/var/www/quillmd-front/.t && mv -T /r/var/www/quillmd-front/.t /r/var/www/quillmd-front/current && echo SET' | grep -q SET \
  || no "5: put current in a third state"
root_route_exec "qf-chroot-$$-10-third" root-swap /dev/null "$(script_of swap-from.sh)" qf-swap-back 0123456789ab abcdef012345
expect "5: a third state: swap-from.sh refuses (exit 3, current-in-a-third-state) and current is left as it was" \
  test "$BG_RC" -eq 3 -a -n "$(printf '%s\n' "$BG_OUT" | grep 'current-in-a-third-state releases/fedcba987654')" -a "$(cur_of)" = "releases/fedcba987654"
root_route_exec "qf-chroot-$$-11-stage-wrong-prev" root-stage "$RUN/site2.tar" "$(script_of stage-update.sh)" qf-stage-update 0123456789ab abcdef012345 20261129T000002Z
expect "5: stage-update.sh refuses while current is not releases/<prev> (nothing moved: releases/0123456789ab still there)" \
  test "$BG_RC" -eq 3 -a -n "$(printf '%s\n' "$BG_OUT" | grep 'STAGE-FAIL current-is-not-releases/abcdef012345')" -a -n "$(in_root 'test -d /r/var/www/quillmd-front/releases/0123456789ab && echo y')"
in_root_rw 'ln -s releases/abcdef012345 /r/var/www/quillmd-front/.t && mv -T /r/var/www/quillmd-front/.t /r/var/www/quillmd-front/current && echo SET' | grep -q SET || no "5: current back"
root_route_exec "qf-chroot-$$-12-stage-again" root-stage "$RUN/site2.tar" "$(script_of stage-update.sh)" qf-stage-update 0123456789ab abcdef012345 20261129T000003Z
expect "5: an earlier attempt's releases/0123456789ab is moved aside into attic/<ts>-update/, then staged afresh" \
  test "$BG_RC" -eq 0 -a -n "$(printf '%s\n' "$BG_OUT" | grep 'MOVED-ASIDE releases/0123456789ab -> attic/20261129T000003Z-update/0123456789ab')" \
       -a -n "$(in_root 'test -f /r/var/www/quillmd-front/attic/20261129T000003Z-update/0123456789ab/index.html && test -f /r/var/www/quillmd-front/releases/0123456789ab/index.html && echo y')"
root_route_exec "qf-chroot-$$-13-stage-same" root-stage "$RUN/site2.tar" "$(script_of stage-update.sh)" qf-stage-update abcdef012345 abcdef012345 20261129T000004Z
expect "5: stage-update.sh refuses a new release that is the current one" test "$BG_RC" -eq 3 -a -n "$(printf '%s\n' "$BG_OUT" | grep 'STAGE-FAIL new-is-prev')"
in_root_rw 'mv /r/etc/nginx/sites-enabled/quillfront /r/etc/nginx/quillfront-link-aside && echo SET' | grep -q SET || no "5: take the test link away"
root_route_exec "qf-chroot-$$-14-stage-noqf" root-stage "$RUN/site2.tar" "$(script_of stage-update.sh)" qf-stage-update 0123456789ab abcdef012345 20261129T000005Z
expect "5: stage-update.sh refuses where quillfront is not installed" test "$BG_RC" -eq 3 -a -n "$(printf '%s\n' "$BG_OUT" | grep 'STAGE-FAIL quillfront-not-installed')"
expect "5: every update step's container is gone" test -z "$(docker ps -a --format '{{.Names}}' | grep -E "^qf-chroot-$$-(6|7|8|9|10|11|12|13|14)-" || true)"

summary "route-chroot"
