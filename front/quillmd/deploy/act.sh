#!/usr/bin/env bash
# ============================================================================
# THE QUILLMD FRONT PAGE ACT (D465, D467, 2026-11-29)
# ----------------------------------------------------------------------------
#   bash front/quillmd/deploy/act.sh [--dry-run] [--declaration <path>] <repo checkout root>
#   bash front/quillmd/deploy/act.sh --budget          (the time budget and the ceiling to name)
#
# Host nginx serves the new front page itself for exactly "/" and the page's own files
# (/site.css, /site.js, /fonts/...) on quillmd.com and www.quillmd.com, from a file of its own:
# /etc/nginx/sites-available/quillfront, enabled by the link sites-enabled/quillfront. nginx
# reads sites-enabled/* in sorted order, "quillfront" sorts before "quillmd", so its server block
# (the quillmd vhost's :443 listen and TLS lines with the page's locations) is the one nginx uses
# for the two names; every other path answers a 301 to "/" (D467: the old site comes off
# quillmd.com; nothing is proxied to Caddy from these names). The old marketing container, its
# image and Caddy are not touched. The act writes NOTHING else under /etc/nginx: the quillmd
# vhost keeps every byte, so CPT Studio's installer (which pins it at QUILLMD_VHOST_AFTER) keeps
# reading it as coupled.
# It runs ONLY through the ruled-act door, from a clean checkout of the merge commit that lands
# docs/foundation/mutations/20261129-quillmd-front-page.md:
#
#   RULED_ACT_MAX_SECS=<act.sh --budget> bash scripts/run-ruled-mutation.sh \
#     --declaration docs/foundation/mutations/20261129-quillmd-front-page.md \
#     -- bash front/quillmd/deploy/act.sh "$PWD"
#
# Every step is bounded and logged, run as a background job the act waits for (steps.sh):
#   (a) PRE    the declaration's manifest equals this checkout; the quillmd vhost is
#              QUILLMD_VHOST_AFTER; quillfront's file and link do not exist; /var/www/quillmd-front
#              holds nothing or only an earlier attempt's leftovers; the routes quillfront takes
#              are exactly quillmd.com and www.quillmd.com on 0.0.0.0:443 and [::]:443; nginx -t
#              passes; every file under /etc/nginx listed (sha256); nothing under /etc/nginx and no
#              file the configuration names changed after the running workers started; the hosts
#              answer as declared; check-cotenants.sh is green
#   (b) STAGE  an earlier attempt's leftovers moved aside into attic/<UTC>-stage/; the site into
#              /var/www/quillmd-front/releases/<sha12>/ (755/644 root:root), verified file by
#              file; current -> releases/<sha12> by an atomic rename
#   (c) VHOST  quillfront's file, then its link; nginx -t adds exactly the declared warnings;
#              /etc/nginx as PRE listed it plus the two paths; a reload, confirmed by new workers
#   (d) POST   the page's bytes and headers on both hosts over IPv4 and IPv6; the old site's
#              paths a 301 to "/"; every co-tenant as at PRE; check-cotenants.sh; the quillmd vhost
#              still QUILLMD_VHOST_AFTER; /etc/nginx as PRE listed it plus the two paths
#   (e) on any failure or signal after (c) began: the link, then the file, moved aside into
#              /var/www/quillmd-front/attic/<UTC>-rollback/, nginx -t, a reload, confirmed, the old
#              site confirmed back on "/", exit non-zero naming the step. A signal during the
#              rollback is ignored: it runs to its end (its steps keep their bounds)
#
# Exit: 0 done | 1 refused, nothing changed | 3 stopped in STAGE or refused before writing under
#       /etc/nginx: nothing serves the staged files | 4 failed after (c) began, ROLLED BACK |
#       5 the rollback did NOT complete: MANUAL ACTION (printed) | 64 usage
# ============================================================================
set -uo pipefail
umask 022
export LC_ALL=C

USAGE="usage: bash front/quillmd/deploy/act.sh [--dry-run] [--declaration <path>] <repo checkout root> | --budget"
DRY=0; BUDGET_ONLY=0; DECL_ARG=""; REPO_ARG=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1; shift ;;
    --budget) BUDGET_ONLY=1; shift ;;
    --declaration) [ $# -ge 2 ] || { echo "$USAGE"; exit 64; }; DECL_ARG="$2"; shift 2 ;;
    --declaration=*) DECL_ARG="${1#*=}"; shift ;;
    -h|--help) echo "$USAGE"; exit 0 ;;
    -*) echo "$USAGE"; exit 64 ;;
    *) [ -z "$REPO_ARG" ] || { echo "$USAGE"; exit 64; }; REPO_ARG="$1"; shift ;;
  esac
done
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd -P)"
. "$SELF_DIR/steps.sh" || { echo "🔴 cannot read $SELF_DIR/steps.sh"; exit 64; }
if [ "$BUDGET_ONLY" = 1 ]; then budget_report; exit 0; fi
[ -n "$REPO_ARG" ] || { echo "$USAGE"; exit 64; }
REPO="$(cd "$REPO_ARG" 2>/dev/null && pwd -P)" || { echo "🔴 no such directory: $REPO_ARG"; exit 64; }

MODE="${ACT_MODE:-prod}"
case "$MODE" in prod|test) ;; *) echo "🔴 ACT_MODE must be prod or test, not '$MODE'"; exit 64 ;; esac
if [ "$MODE" = prod ] && env | grep -q '^ACT_TEST_'; then
  echo "🔴 ACT_TEST_* variables are set while ACT_MODE is prod. They exist for the test harness only. Refusing."
  exit 64
fi

DEPLOY="$REPO/front/quillmd/deploy"
SITE="$REPO/front/quillmd/site"
HELPER="$DEPLOY/frontdeploy.py"
LIVE_VHOST=/etc/nginx/sites-available/quillmd
QF_FILE=/etc/nginx/sites-available/quillfront
QF_LINK=/etc/nginx/sites-enabled/quillfront
WEB=/var/www/quillmd-front
DEFAULT_DECL=docs/foundation/mutations/20261129-quillmd-front-page.md
T0=$(date +%s)
TS=$(date -u +%Y%m%dT%H%M%SZ)
CEILING="${RULED_ACT_MAX_SECS:-3600}"
case "$CEILING" in ''|*[!0-9]*) CEILING=3600 ;; esac
CEILING=$((10#$CEILING)); [ "$CEILING" -ge 1 ] || CEILING=3600
NEED="$(budget_need)"; NEED_C="$(budget_need_c)"

RECEIPTS=""; STEPDIR=""; PHASE=pre; STEP="start"; CHANGED=0; RELOAD_ATTEMPTED=0; ROLLING_BACK=0; FAST=0
DRY_PROBLEMS=0; FAILED_AT=""; CAP_OUT=""; CAP_RC=0; ROOT_STDIN=/dev/null; ROOT_UNCERTAIN=""
PY=(python3 -I -B "$HELPER")

say() {
  local line; line="$(date -u +%H:%M:%SZ) $*"
  printf '%s\n' "$line"
  [ -n "$RECEIPTS" ] && printf '%s\n' "$line" >> "$RECEIPTS/act.log"
  return 0
}
show() {
  [ -n "${1:-}" ] || return 0
  printf '%s\n' "$1" | sed 's/^/      | /'
  [ -n "$RECEIPTS" ] && printf '%s\n' "$1" | sed 's/^/      | /' >> "$RECEIPTS/act.log"
  return 0
}
step() { STEP="$1"; say "── $PHASE / $1: $2"; }
elapsed() { echo $(( $(date +%s) - T0 )); }
left() { echo $(( CEILING - $(elapsed) )); }
receipt() { [ -n "$RECEIPTS" ] && printf '%s\n' "$2" > "$RECEIPTS/$1"; return 0; }

meaning() {
  case "$1" in
    0) echo "DONE: the new front page serves / on quillmd.com and www.quillmd.com" ;;
    1) echo "REFUSED before any change: nothing has been changed" ;;
    3) echo "STOPPED before anything under /etc/nginx was written: nothing serves $WEB" ;;
    4) echo "FAILED after the vhost step began; ROLLED BACK: quillfront's link and file moved aside" ;;
    5) echo "FAILED and the rollback did NOT complete: MANUAL ACTION below" ;;
    *) echo "exit $1" ;;
  esac
}

budget_check_used() {  # the steps run against the budget table: a phase that ran more is a stale table
  local k ph lab v e n=0 want
  for k in "${!USED[@]}"; do
    ph=${k%%:*}; lab=${k#*:}
    [ "$lab" = root-create ] && continue   # part of every root step's worst case
    [ "$ph" = rollback ] && [ "$FAST" = 1 ] && ph=fast
    v="STEPS_$ph"; want=0
    for e in ${!v}; do [ "${e%:*}" = "$lab" ] && want=${e#*:}; done
    if [ "${USED[$k]}" -gt "$want" ]; then
      say "⚠️  BUDGET TABLE OUT OF DATE: phase $ph ran ${USED[$k]} '$lab' step(s), steps.sh counts $want"; n=$((n + 1))
    fi
  done
  return 0
}

finish() {
  local rc="$1"
  trap '' TERM INT HUP
  [ "$DRY" = 1 ] || budget_check_used
  if [ "$DRY" = 1 ]; then
    if [ "$rc" -eq 0 ] && [ "$DRY_PROBLEMS" -gt 0 ]; then rc=1; fi
    say "════ DRY-RUN END: $DRY_PROBLEMS check(s) would have stopped the act; exit $rc. Nothing was written, no docker was run."
    exit "$rc"
  fi
  [ -n "$RECEIPTS" ] && printf 'exit=%s\nmeaning=%s\nfailed_at=%s\nlast_step=%s\nhead=%s\nelapsed=%ss\nreload_attempted=%s\n' \
    "$rc" "$(meaning "$rc")" "$FAILED_AT" "$PHASE / $STEP" "${HEAD_SHA:-}" "$(elapsed)" "$RELOAD_ATTEMPTED" > "$RECEIPTS/result.txt"
  say "════ RESULT: exit $rc: $(meaning "$rc")  (after $(elapsed)s; receipts: ${RECEIPTS:-none})"
  [ "$rc" -eq 0 ] || say "   the step that failed: ${FAILED_AT:-a signal or an unexpected stop in $PHASE / $STEP}"
  echo "__RULED_ACT_COMPLETE__"
  exit "$rc"
}

manual() {
  say "🔴🔴 MANUAL ACTION: the rollback did not complete ($*)."
  say "   quillfront is two paths: the link $QF_LINK and the file $QF_FILE ($QF_SHA_SHORT...)."
  say "   Through the documented root route (docker run --rm --pid=host --security-opt apparmor=unconfined"
  say "   -v /:/host alpine:3 chroot /host /bin/sh -c '...'), first read them:"
  say "     ls -l $QF_LINK; sha256sum $QF_FILE /etc/nginx/sites-available/quillmd"
  say "   then, only if the link points at $QF_FILE and the file's sha256 is ${QF_SHA:-the quillfront row of the manifest}:"
  say "     mkdir -p $WEB/attic/manual-$TS && mv $QF_LINK $WEB/attic/manual-$TS/ && mv $QF_FILE $WEB/attic/manual-$TS/"
  say "     && /usr/sbin/nginx -t && kill -HUP \$(cat /run/nginx.pid)"
  say "   and confirm: https://quillmd.com/ answers via Caddy; bash scripts/check-cotenants.sh exits 0; the quillmd"
  say "   vhost's sha256 is still ${QM_SHA:-QUILLMD_VHOST_AFTER}. If either path is not ours, someone else changed it: stop and ask."
  finish 5
}

# a failed check: what it means depends on the phase
bad() {
  [ -n "$FAILED_AT" ] || FAILED_AT="$PHASE / $STEP: $*"
  if [ "$DRY" = 1 ]; then
    DRY_PROBLEMS=$((DRY_PROBLEMS + 1)); say "🔴 [dry-run] the act would stop here ($PHASE / $STEP): $*"; return 0
  fi
  case "$PHASE" in
    pre)   say "🔴 REFUSED ($STEP): $*"; say "   Nothing has been changed."; finish 1 ;;
    stage) say "🔴 FAILED ($STEP): $*"; say "   Nothing under /etc/nginx was written; nothing serves $WEB."; finish 3 ;;
    *)     say "🔴 FAILED ($STEP): $*"; rollback "$STEP: $*" ;;
  esac
}

# test-harness hooks: inert unless ACT_MODE=test (and refused above in prod)
test_hook() {
  [ "$MODE" = test ] || return 0
  local v="ACT_TEST_HOOK_$1"
  if [ -n "${!v:-}" ]; then say "   [test] hook $1"; eval "${!v}"; fi
  return 0
}
test_fault() { [ "$MODE" = test ] && [ "${ACT_TEST_FAULT:-}" = "$1" ]; }

on_signal() {
  trap '' TERM INT HUP
  if [ "$PHASE" = rollback ]; then
    # not reached: rollback() ignores the three signals from its first line. Kept so that a signal
    # here could never stop a rollback step or abandon the rollback.
    say "⚠️  signal $1 during the rollback: ignored, the rollback goes on"; return 0
  fi
  say "⚠️  signal $1 during $PHASE / $STEP ($(elapsed)s in, the ceiling at ${CEILING}s)"
  stop_step
  [ -n "$STOP_PROBLEM" ] && say "🔴 $STOP_PROBLEM"
  [ "$DRY" = 1 ] && finish 1
  case "$PHASE" in
    pre) finish 1 ;;
    stage) [ -n "$STOP_PROBLEM" ] && say "   the stopped step may have left a partial release in $WEB (inert: nothing serves it)"; finish 3 ;;
    vhost|post)
      if [ "$CHANGED" = 0 ]; then say "   nothing under /etc/nginx was written yet"; PHASE=stage; finish 3; fi
      if [ "$(left)" -le 20 ]; then FAST=1; say "   within 20 s of the door's ceiling: the fast rollback (no HTTP checks)"; fi
      [ -n "$STOP_PROBLEM" ] && manual "the stopped step could not be confirmed gone: $STOP_PROBLEM"
      rollback "signal $1 during $STEP" ;;
    done) finish 0 ;;   # every POST check had passed
    *) manual "signal $1 in an unexpected phase ($PHASE)" ;;
  esac
}
trap 'on_signal TERM' TERM; trap 'on_signal INT' INT; trap 'on_signal HUP' HUP

# ── the ways to reach the host ──────────────────────────────────────────────
# host_ro: READ-ONLY. Production: this user's own shell (every path read is world-readable).
# Test: docker exec into the test host.
host_ro() {  # host_ro <label> <script> [args...] -> CAP_OUT, CAP_RC
  local label="$1" file="$2"; shift 2
  local script; script="$(cat "$DEPLOY/root/lib.sh" "$DEPLOY/root/$file")"
  if [ "$MODE" = prod ]; then run_bg ro /dev/null /bin/sh -c "$script" "qf-$label" "$@"
  else run_bg ro /dev/null docker exec -i "$ACT_TEST_CONTAINER" /bin/sh -c "$script" "qf-$label" "$@"; fi
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  receipt "ro-$label.txt" "$CAP_OUT"
  return 0
}
# the route of every ROOT step
if [ "$MODE" = prod ]; then
  ROUTE_IMAGE=alpine:3
  ROUTE_ARGS=(--pid=host --security-opt apparmor=unconfined -v /:/host)
  ROUTE_ENTRY=(chroot /host /bin/sh -c)
else
  ROUTE_IMAGE="${ACT_TEST_ROUTE_IMAGE:-nginx:1.24.0-alpine}"
  ROUTE_ARGS=(--volumes-from "${ACT_TEST_CONTAINER:-none}" --pid="container:${ACT_TEST_CONTAINER:-none}")
  ROUTE_ENTRY=(/bin/sh -c)
fi
# root_exec: ROOT. One named container per step (steps.sh root_route_exec). Skipped (printed)
# in --dry-run.
root_exec() {  # root_exec <label> <bound label> <script> [args...] -> CAP_OUT, CAP_RC; stdin from $ROOT_STDIN
  local label="$1" blabel="$2" file="$3"; shift 3
  local script; script="$(cat "$DEPLOY/root/lib.sh" "$DEPLOY/root/$file")"
  if [ "$DRY" = 1 ]; then
    say "   [dry-run] root step root/$file${*:+ $*} (bounded $(bound_of "$blabel")s): not run"
    count_step "$blabel"; CAP_OUT=""; CAP_RC=0; ROOT_STDIN=/dev/null; return 0
  fi
  if [ "$MODE" = test ] && [ "${ACT_TEST_SLOW_STEP:-}" = "$label" ]; then
    script="sleep ${ACT_TEST_SLOW_SECS:-60}
$script"; say "   [test] this step sleeps ${ACT_TEST_SLOW_SECS:-60}s first (ACT_TEST_SLOW_STEP)"
  fi
  STEP_SEQ=$((STEP_SEQ + 1))
  local name; name="qf-act-$(printf '%s' "$TS" | tr 'A-Z' 'a-z')-$$-$STEP_SEQ-$label"
  say "   root step $STEP_SEQ: root/$file${*:+ $*} (container $name, bounded $(bound_of "$blabel")s)"
  local inf="$ROOT_STDIN"; ROOT_STDIN=/dev/null
  root_route_exec "$name" "$blabel" "$inf" "$script" "qf-$label" "$@"
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  if [ "$CAP_RC" -eq 124 ] || [ "$CAP_RC" -eq 137 ]; then CAP_OUT="$CAP_OUT
[the root step outran its $(bound_of "$blabel")s bound and was stopped]"; fi
  if [ "$ROUTE_GONE" = 1 ]; then CAP_OUT="$CAP_OUT
[container $name gone: docker ps -a lists no such name]"
  else CAP_OUT="$CAP_OUT
[container $name NOT confirmed gone]"; ROOT_UNCERTAIN="$name"; fi
  receipt "$STEP_SEQ-$label.txt" "$CAP_OUT"
  if [ "${ROOT_QUIET:-0}" = 1 ]; then
    show "$(printf '%s\n' "$CAP_OUT" | grep -vE '^(E|E-LINK|N|S) ' ; printf '(%d listing lines: receipts %s)' "$(printf '%s\n' "$CAP_OUT" | grep -cE '^(E|N|S) ')" "$STEP_SEQ-$label.txt")"
  else
    show "$CAP_OUT"
  fi
  ROOT_QUIET=0
  [ "$ROUTE_GONE" = 1 ] || bad "the root step's container $name could not be confirmed gone: part of it might still run"
  return 0
}
has() { printf '%s\n' "$CAP_OUT" | grep -q -- "$1"; }
py() {  # py <args...> -> CAP_OUT, CAP_RC (the helper's own output is shown)
  run_bg helper /dev/null "${PY[@]}" "$@"
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  show "$CAP_OUT"
  return 0
}
git_q() {  # git_q <args...> -> CAP_OUT (its stdout and stderr), CAP_RC
  run_bg git /dev/null git -C "$REPO" "$@"
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  return 0
}
probe() {  # probe <phase> <bound label> [extra args] -> CAP_OUT, CAP_RC
  local ph="$1" lab="$2"; shift 2
  local secs; secs="$(bound_of "$lab")"
  run_bg "$lab" /dev/null "${PY[@]}" probe --repo "$REPO" --phase "$ph" --conf-dir "$CONF_DIR" --deadline-secs "$((secs - 30))" "$@"
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  show "$CAP_OUT"
  return 0
}
etc_state() {  # etc_state <receipt name>: the root listing of /etc/nginx and of the named files
  ROOT_QUIET=1
  root_exec "etc-$1" root-etc etc-state.sh sha
  if [ "$DRY" = 0 ]; then
    { [ "$CAP_RC" -eq 0 ] && has '^ETC-STATE-DONE$' && has '^NGINX-T-DUMP-RC=0$'; } || bad "the listing of /etc/nginx did not complete"
    printf '%s\n' "$CAP_OUT" > "$RECEIPTS/etc-$1.txt"
  fi
}

# ── the rollback (e) ────────────────────────────────────────────────────────
rollback() {
  # From here the rollback runs to its end: TERM, INT and HUP are ignored (a signal must not leave
  # quillfront half-removed or loaded). Its steps keep their bounds; each step's own timeout still
  # stops it. Only a KILL can stop the act now, and NEED_C keeps the door's ceiling out of it.
  trap '' TERM INT HUP
  [ "$ROLLING_BACK" = 1 ] && manual "a failure inside the rollback: $*"
  ROLLING_BACK=1; PHASE=rollback
  say "⏪ ROLLBACK, because: $*"
  say "   TERM, INT and HUP are ignored from here until the rollback ends"
  test_hook BEFORE_ROLLBACK
  local r_restore=root-restore r_ngt=root-nginx-t r_reload=root-reload wait=20
  [ "$FAST" = 1 ] && { r_restore=fast-restore; r_ngt=fast-nginx-t; r_reload=fast-reload; wait=6; }
  step restore "quillfront's link, then its file, moved aside into $WEB/attic/$TS-rollback/"
  root_exec restore "$r_restore" restore.sh "$QF_SHA" "$TS"
  has '^RESTORE-OK$' || manual "the restore did not complete (see its output above)"
  step nginx-t "nginx -t without quillfront"
  root_exec nginx-t-restored "$r_ngt" nginx-test.sh
  { [ "$CAP_RC" -eq 0 ] && has 'test is successful'; } || manual "nginx -t fails without quillfront: NOT reloaded"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/nginx-t-rollback.out"
  local etc_same=unread
  if [ "$FAST" = 0 ]; then
    py nginx-t-compare --before "$RECEIPTS/nginx-t-pre.out" --after "$RECEIPTS/nginx-t-rollback.out" --same
    [ "$CAP_RC" -eq 0 ] || say "⚠️  nginx -t's warnings without quillfront are not PRE's (above): THE FINDING, reported"
    step etc "/etc/nginx and the files the configuration names, against PRE's listing"
    ROOT_QUIET=1
    root_exec etc-rollback root-etc etc-state.sh sha
    if [ "$CAP_RC" -eq 0 ] && has '^ETC-STATE-DONE$'; then
      printf '%s\n' "$CAP_OUT" > "$RECEIPTS/etc-rollback.txt"
      py etc-compare --pre "$RECEIPTS/etc-pre.txt" --now "$RECEIPTS/etc-rollback.txt" --repo "$REPO" --act absent
      if [ "$CAP_RC" -eq 0 ]; then etc_same=yes; else etc_same=no; fi
    fi
  fi
  if [ "$RELOAD_ATTEMPTED" = 1 ]; then
    step reload "reload (nginx may be running quillfront), and confirm the workers changed"
  elif [ "$etc_same" = yes ]; then
    step reload "reload: /etc/nginx is exactly as PRE read it, which PRE found loaded; confirm the workers changed"
  else
    say "   NOT reloading: nginx never loaded quillfront, and /etc/nginx is $( [ "$etc_same" = no ] && echo 'NOT as PRE read it (above): a reload would load somebody else'\''s change' || echo 'unread (fast rollback)')"
  fi
  if [ "$RELOAD_ATTEMPTED" = 1 ] || [ "$etc_same" = yes ]; then
    root_exec reload-restored "$r_reload" reload.sh "$wait"
    has '^RELOAD-CONFIRMED' || manual "the reload without quillfront was not confirmed"
  fi
  if [ "$FAST" = 1 ]; then
    say "⚠️  fast rollback (a signal at the ceiling): the HTTP checks were skipped. Check https://quillmd.com/ answers via Caddy."
    finish 4
  fi
  [ "$etc_same" = no ] && say "⚠️  /etc/nginx differs from PRE's listing in something that is not ours (above): THE FINDING, not touched"
  step http "the old site back on /, every co-tenant as at PRE"
  probe rollback probe-rollback --pre "$RECEIPTS/pre.json" --out "$RECEIPTS/rollback.json"
  case "$CAP_RC" in
    0) finish 4 ;;
    3) say "⚠️  the old site is back on /, but a row above differs from PRE: THE FINDING, read it"; finish 4 ;;
    *) manual "the old site is not confirmed back on / after the rollback" ;;
  esac
}

# ============================================================================
say "════ QuillMD front page act (D465, D467): $( [ "$DRY" = 1 ] && echo 'DRY-RUN, writes nothing' || echo 'LIVE' ), mode $MODE"
say "   checkout $REPO"
if [ "$DRY" = 0 ]; then
  RECEIPTS="${ACT_RECEIPTS_DIR:-$HOME/quillmd-front-act}/$TS-$$"
  mkdir -p -m 700 "$RECEIPTS" "$RECEIPTS/steps" || { echo "🔴 cannot create the receipts directory $RECEIPTS"; exit 1; }
  STEPDIR="$RECEIPTS/steps"
  say "   receipts: $RECEIPTS"
fi

# ── (a) PRE ─────────────────────────────────────────────────────────────────
PHASE=pre
step tools "the tools this act needs, and that this act.sh is the checkout's"
for t in python3 git tar sha256sum timeout sed grep; do command -v "$t" >/dev/null 2>&1 || bad "missing tool: $t"; done
[ "$SELF_DIR" = "$DEPLOY" ] || bad "this act.sh ($SELF_DIR) is not the checkout's ($DEPLOY)"
if [ "$DRY" = 1 ]; then
  say "   [dry-run] docker and the alpine:3 image are not checked (no docker in a dry-run)"; count_step image
else
  command -v docker >/dev/null 2>&1 || bad "missing tool: docker"
  if [ "$MODE" = prod ]; then
    run_bg image /dev/null docker image inspect alpine:3; [ "$BG_RC" -eq 0 ] || bad "the alpine:3 image is not on this host (the act never pulls)"
  else
    run_bg image /dev/null docker inspect "$ACT_TEST_CONTAINER"; [ "$BG_RC" -eq 0 ] || bad "the test container '$ACT_TEST_CONTAINER' is not running"
  fi
fi
for f in "$HELPER" "$DEPLOY/steps.sh" "$DEPLOY/root/lib.sh" "$DEPLOY/nginx/quillfront" "$DEPLOY/nginx/quillmd.baseline" \
         "$DEPLOY/nginx/quillfront-locations.in" "$SITE/index.html" "$REPO/cpt-studio/ops/install.py"; do
  [ -f "$f" ] || bad "missing in the checkout: ${f#"$REPO"/}"
done

step checkout "a clean git checkout, run from inside the door"
git_q rev-parse --verify HEAD; HEAD_SHA="$(printf '%s' "$CAP_OUT" | head -n 1)"
[ "$CAP_RC" -eq 0 ] && [ "${#HEAD_SHA}" -eq 40 ] || { bad "not a git checkout with a HEAD: $REPO"; HEAD_SHA=0000000000000000000000000000000000000000; }
SHA12="${HEAD_SHA:0:12}"
git_q rev-parse --show-toplevel; TOP="$(printf '%s' "$CAP_OUT" | head -n 1)"
[ "$TOP" = "$REPO" ] || bad "$REPO is not the top of its git checkout ($TOP)"
# tracked files anywhere, and untracked files where the act reads (front/quillmd, the door's
# scripts, the declarations, CPT Studio's installer); the manifest below pins every deployed byte too
git_q status --porcelain --untracked-files=no; D1="$CAP_OUT"; R1=$CAP_RC
git_q status --porcelain --untracked-files=all -- front/quillmd scripts docs/foundation/mutations cpt-studio/ops; D2="$CAP_OUT"; R2=$CAP_RC
[ "$R1" -eq 0 ] && [ "$R2" -eq 0 ] || bad "git status failed"
DIRTY="$(printf '%s\n%s\n' "$D1" "$D2" | grep . | sort -u | head -n 5 || true)"
[ -z "$DIRTY" ] || bad "the checkout is not clean: $(printf '%s' "$DIRTY" | tr '\n' ';')"
say "   HEAD $HEAD_SHA (the release will be releases/$SHA12)"
DECL_REL="${RULED_MUTATION_DECLARATION:-${DECL_ARG:-$DEFAULT_DECL}}"
case "$DECL_REL" in /*) DECL_PATH="$DECL_REL" ;; *) DECL_PATH="$REPO/$DECL_REL" ;; esac
if [ "$DRY" = 0 ]; then
  [ -n "${RULED_MUTATION_DECLARATION:-}" ] && [ -n "${RULED_MUTATION_DECL_COMMIT:-}" ] \
    || bad "not inside the ruled-act door (RULED_MUTATION_DECLARATION / RULED_MUTATION_DECL_COMMIT unset). Run it through scripts/run-ruled-mutation.sh."
  [ "$(pwd -P)" = "$REPO" ] || bad "the door runs in $(pwd -P), not in this checkout ($REPO): the declaration it judged is not this one"
  git_q merge-base --is-ancestor "${RULED_MUTATION_DECL_COMMIT:-x}" HEAD
  [ "$CAP_RC" -eq 0 ] || bad "the declaration's commit ${RULED_MUTATION_DECL_COMMIT:-?} is not an ancestor of HEAD"
else
  say "   [dry-run] not inside the door: the door's own checks are not repeated"; count_step git
fi
if [ -f "$DECL_PATH" ]; then
  git_q ls-files --error-unmatch -- "$DECL_PATH"; [ "$CAP_RC" -eq 0 ] || bad "the declaration is not tracked: $DECL_REL"
  git_q diff --quiet HEAD -- "$DECL_PATH"; [ "$CAP_RC" -eq 0 ] || bad "the declaration is modified against HEAD: $DECL_REL"
else
  bad "no declaration at $DECL_REL"
fi

step budget "the door's ceiling covers the act's worst case (front/quillmd/deploy/steps.sh)"
say "   RULED_ACT_MAX_SECS=$CEILING; the act needs $NEED (every step's bound, a full rollback, the margin); (c) needs $NEED_C left"
if [ "$DRY" = 0 ] && [ "$CEILING" -lt "$NEED" ]; then
  if [ "$MODE" = test ] && [ -n "${ACT_TEST_IGNORE_BUDGET:-}" ]; then say "   [test] the budget is ignored (ACT_TEST_IGNORE_BUDGET)"
  else bad "RULED_ACT_MAX_SECS=$CEILING is below what this act needs to finish and roll back ($NEED): run it with RULED_ACT_MAX_SECS=$(budget_ceiling)"; fi
fi

step manifest "the declaration's manifest equals this checkout; the site, its CSP and quillfront agree"
py check-site --repo "$REPO"
[ "$CAP_RC" -eq 0 ] || bad "check-site refuses this site (above)"
py check-decl --repo "$REPO" --declaration "$DECL_PATH"
[ "$CAP_RC" -eq 0 ] || bad "the declaration's manifest is not this checkout (above)"
run_bg helper /dev/null "${PY[@]}" manifest --repo "$REPO"; MANIFEST_OUT="$BG_OUT"
receipt manifest.txt "$MANIFEST_OUT"
mrow() { printf '%s\n' "$MANIFEST_OUT" | awk -v k="$1" '$1==k {sub("sha256=","",$2); print $2; exit}'; }
QM_SHA="$(mrow quillmd-vhost)"; QF_SHA="$(mrow quillfront)"; QF_SHA_SHORT="${QF_SHA:0:12}"
[ "${#QM_SHA}" -eq 64 ] && [ "${#QF_SHA}" -eq 64 ] || bad "cannot read the manifest's sha256 values"
say "   the quillmd vhost must stay $QM_SHA; quillfront $QF_SHA"

step cpt-pin "CPT Studio's installer pins the quillmd vhost: it must be its QUILLMD_VHOST_AFTER, before and after"
py cpt-pin --repo "$REPO"
CPT_AFTER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^QUILLMD_VHOST_AFTER //p')"
[ "$CAP_RC" -eq 0 ] && [ "$CPT_AFTER" = "$QM_SHA" ] || bad "cpt-studio/ops/install.py's QUILLMD_VHOST_AFTER (${CPT_AFTER:-unread}) is not the manifest's quillmd-vhost ($QM_SHA)"

if [ "$MODE" = prod ]; then CONF_DIR=/etc/nginx/sites-enabled; CONFD_DIR=/etc/nginx/conf.d
else CONF_DIR="${ACT_TEST_CONF_DIR:?ACT_TEST_CONF_DIR is required in test mode}"; CONFD_DIR="${ACT_TEST_CONFD_DIR:-}"; fi
step routes "nginx's own rule on the enabled vhosts: quillfront takes quillmd.com and www.quillmd.com on 0.0.0.0:443 and [::]:443, nothing else"
py route-check --repo "$REPO" --conf-dir "$CONF_DIR" ${CONFD_DIR:+--confd-dir "$CONFD_DIR"}
[ "$CAP_RC" -eq 0 ] || bad "the routes quillfront would take are not the declared ones (above)"

step live-state "the quillmd vhost is QUILLMD_VHOST_AFTER; quillfront's file and link do not exist; $WEB holds nothing of a live release"
host_ro inspect inspect.sh
show "$CAP_OUT"
[ "$CAP_RC" -eq 0 ] && has '^INSPECT-DONE$' || bad "cannot read the live state"
has "^VHOST 644 0 0 [0-9]* $QM_SHA\$" || bad "the quillmd vhost is not QUILLMD_VHOST_AFTER (644 root:root, sha256 $QM_SHA)"
has '^ENABLED \.\./sites-available/quillmd$' || bad "sites-enabled/quillmd is not the symlink ../sites-available/quillmd"
has '^QF-FILE absent$' || bad "$QF_FILE already exists ($(printf '%s\n' "$CAP_OUT" | sed -n 's/^QF-FILE //p')): move it aside by hand first (README, after a hard kill)"
has '^QF-LINK absent$' || bad "$QF_LINK already exists ($(printf '%s\n' "$CAP_OUT" | sed -n 's/^QF-LINK //p'))"
if has '^WEB absent$'; then
  say "   $WEB does not exist: a first install"
elif has '^WEB present$'; then
  # nothing serves $WEB while quillfront is absent: an earlier attempt's leftovers are accepted
  # here, and STAGE moves them aside (attic/<UTC>-stage/); anything else is not ours
  OTHER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-TOP //p' | grep -vxE 'D releases|L current|D attic|L \.current-[0-9]{8}T[0-9]{6}Z-[0-9]+' || true)
$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-RELEASE //p' | grep -vxE 'D [0-9a-f]{12}|D \.staging-[0-9a-f]{12}-[0-9]{8}T[0-9]{6}Z-[0-9]+' || true)"
  OTHER="$(printf '%s\n' "$OTHER" | grep . || true)"
  [ -z "$OTHER" ] || bad "$WEB holds something that is not an earlier attempt's ($(printf '%s' "$OTHER" | tr '\n' ';')): not ours, not moved"
  CUR="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-CURRENT //p')"
  case "$CUR" in none|releases/[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]) ;;
    *) bad "$WEB/current points at '$CUR', not at a release" ;; esac
  say "   $WEB holds an earlier attempt's leftovers (current: $CUR; releases: $(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-RELEASE D //p' | tr '\n' ' ')): nothing serves them; STAGE moves them aside"
else
  bad "$WEB is not a plain directory"
fi

step render "quillfront from the LIVE quillmd vhost: equal to the checkout's, byte for byte"
if [ "$DRY" = 0 ]; then
  if [ "$MODE" = prod ]; then run_bg ro /dev/null cat -- "$LIVE_VHOST"
  else run_bg ro /dev/null docker exec "$ACT_TEST_CONTAINER" cat -- "$LIVE_VHOST"; fi
  [ "$BG_RC" -eq 0 ] || bad "cannot read the live quillmd vhost"
  cp -p "$STEPDIR/$(printf '%03d' "$RUN_BG_SEQ")-ro.out" "$RECEIPTS/live-quillmd.vhost"
  py render-vhost --repo "$REPO" --vhost-in "$RECEIPTS/live-quillmd.vhost" --expect-vhost "$QM_SHA"
else
  count_step ro
  CAP_OUT="$( { if [ "$MODE" = prod ]; then timeout -k 5 15 cat -- "$LIVE_VHOST"; else timeout -k 5 15 docker exec "$ACT_TEST_CONTAINER" cat -- "$LIVE_VHOST"; fi; } \
    | timeout -k 5 30 "${PY[@]}" render-vhost --repo "$REPO" --vhost-in - --expect-vhost "$QM_SHA" 2>&1)"; CAP_RC=$?
  count_step helper; show "$CAP_OUT"
fi
[ "$CAP_RC" -eq 0 ] || bad "quillfront rendered from the live quillmd vhost is not the checkout's (above)"

step nginx-t "nginx -t on the live configuration, before anything changes"
root_exec nginx-t-pre root-nginx-t nginx-test.sh
if [ "$DRY" = 0 ]; then
  { [ "$CAP_RC" -eq 0 ] && has 'syntax is ok' && has 'test is successful'; } || bad "nginx -t does not pass on the live configuration"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/nginx-t-pre.out"
fi

step etc "every file under /etc/nginx (sha256) and every file the configuration names, as they are now"
if [ "$DRY" = 0 ]; then
  etc_state pre
else
  count_step root-etc
  host_ro etc-nosha etc-state.sh nosha
  ETC_DRY="$CAP_OUT"; say "   [dry-run] read as this user: times only, /etc/nginx only ($(printf '%s\n' "$ETC_DRY" | grep -c '^E ') entries; the root listing with every sha256 and the certificate files is the act's)"
fi

step workers "the nginx master and its workers now"
host_ro workers-pre workers.sh
[ "$CAP_RC" -eq 0 ] && has '^WORKERS-DONE rc=0$' || { show "$CAP_OUT"; bad "cannot read the nginx master and workers"; }
WORKERS_PRE="$CAP_OUT"
PRE_MASTER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^MASTER //p')"
PRE_RUNNING="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WORKER \([0-9]*\) running .*$/\1/p' | sort)"
say "   master $PRE_MASTER, $(printf '%s\n' "$PRE_RUNNING" | grep -c .) running workers"
receipt workers-pre.txt "$CAP_OUT"

step freshness "nothing under /etc/nginx, and no file the configuration names, changed after the running workers started (a reload now would ship it)"
if [ "$DRY" = 0 ]; then
  py freshness --workers "$RECEIPTS/workers-pre.txt" --etc "$RECEIPTS/etc-pre.txt"
else
  CAP_OUT="$(timeout -k 5 30 "${PY[@]}" freshness --workers <(printf '%s\n' "$WORKERS_PRE") --etc <(printf '%s\n' "$ETC_DRY") 2>&1)"; CAP_RC=$?
  count_step helper; show "$CAP_OUT"
fi
[ "$CAP_RC" -eq 0 ] || bad "something under /etc/nginx (or a file it names) changed after the running workers started (above): this reload would ship it. Someone else's pending edit: ask its owner, do not reload around it"

step http "the hosts answer as declared; every co-tenant recorded"
if [ "$DRY" = 1 ]; then probe pre probe-pre; else probe pre probe-pre --out "$RECEIPTS/pre.json"; fi
[ "$CAP_RC" -eq 0 ] || bad "the hosts do not answer as the declaration says they do now (above)"

step co-tenants "scripts/check-cotenants.sh (the public names, through DNS)"
if [ "$MODE" = prod ] && [ "$DRY" = 0 ]; then
  run_bg cotenants /dev/null bash "$REPO/scripts/check-cotenants.sh"; CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC; show "$CAP_OUT"
  [ "$CAP_RC" -eq 0 ] || bad "check-cotenants.sh exits $CAP_RC before anything changed"
elif [ "$DRY" = 1 ]; then
  count_step cotenants; say "   [dry-run] not run (it writes a temporary file); the probe above asked the same five hosts through this nginx"
else
  count_step cotenants; say "   [test] skipped: it probes the public hosts, not the test container"
fi
test_hook AFTER_PRE
say "   PRE complete after $(elapsed)s"

# ── (b) STAGE ───────────────────────────────────────────────────────────────
PHASE=stage
step copy "an earlier attempt's leftovers aside; front/quillmd/site -> $WEB/releases/$SHA12/ (dirs 755, files 644, root:root)"
if [ "$DRY" = 0 ]; then
  run_bg tar /dev/null tar -C "$SITE" --sort=name --owner=0 --group=0 --numeric-owner -cf "$RECEIPTS/site.tar" .
  [ "$BG_RC" -eq 0 ] || bad "cannot pack the site"
  ROOT_STDIN="$RECEIPTS/site.tar"
else count_step tar; fi
root_exec stage root-stage stage.sh "$SHA12" "$TS"
if [ "$DRY" = 0 ]; then
  { [ "$CAP_RC" -eq 0 ] && has '^STAGE-LISTED$'; } || bad "the stage step did not complete"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/stage-listing.txt"
  py verify-listing --repo "$REPO" --listing "$RECEIPTS/stage-listing.txt" --root-line
  [ "$CAP_RC" -eq 0 ] || bad "the release directory is not the checkout's site, file for file"
  step verify "every file again, read back as this user (what the nginx workers will read)"
  host_ro list-release list.sh "$SHA12"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/stage-readback.txt"
  py verify-listing --repo "$REPO" --listing "$RECEIPTS/stage-readback.txt" --root-line
  [ "$CAP_RC" -eq 0 ] || bad "the read-back of the release directory is not the checkout's site"
else count_step helper; count_step helper; count_step ro; fi
step current "$WEB/current -> releases/$SHA12, by an atomic rename"
root_exec current root-swap swap.sh "$SHA12"
[ "$DRY" = 1 ] || has "^SWAP-OK current -> releases/$SHA12" || bad "current was not pointed at releases/$SHA12"
test_hook AFTER_STAGE

# ── (c) VHOST ───────────────────────────────────────────────────────────────
PHASE=vhost
step budget "time left under the door's ceiling covers the vhost step, POST and a full rollback"
if [ "$DRY" = 0 ] && [ "$(left)" -lt "$NEED_C" ]; then
  if [ "$MODE" = test ] && [ -n "${ACT_TEST_IGNORE_BUDGET:-}" ]; then say "   [test] the budget is ignored (ACT_TEST_IGNORE_BUDGET)"
  else PHASE=stage; bad "only $(left)s left under RULED_ACT_MAX_SECS=$CEILING; the vhost step needs $NEED_C to finish or roll back"; fi
fi
say "   $( [ "$DRY" = 1 ] && echo "(dry-run)" || echo "$(left)s left, $NEED_C needed")"
step install "quillfront: the file $QF_FILE, then the link $QF_LINK (nothing else under /etc/nginx)"
if [ "$DRY" = 0 ]; then
  mkdir -m 700 "$RECEIPTS/incoming" && cp -p "$DEPLOY/nginx/quillfront" "$RECEIPTS/incoming/quillfront" \
    || { PHASE=stage; bad "cannot stage quillfront for the install"; }
  run_bg tar /dev/null tar -C "$RECEIPTS/incoming" --owner=0 --group=0 --numeric-owner -cf "$RECEIPTS/quillfront.tar" quillfront
  [ "$BG_RC" -eq 0 ] || { PHASE=stage; bad "cannot pack quillfront"; }
  ROOT_STDIN="$RECEIPTS/quillfront.tar"
  test_hook BEFORE_INSTALL
  CHANGED=1
else count_step tar; fi
root_exec install root-install install.sh "$QM_SHA" "$QF_SHA" "$TS"
if [ "$DRY" = 0 ]; then
  if has 'NGINX-UNTOUCHED'; then
    CHANGED=0; PHASE=stage
    bad "the install step refused before writing anything under /etc/nginx (above)"
  fi
  has '^INSTALL-OK' || bad "the install step did not complete"
  test_fault install && bad "[test] fault injected after the install step"
fi
step nginx-t "nginx -t with quillfront: exactly the declared warnings added"
root_exec nginx-t-new root-nginx-t nginx-test.sh
if [ "$DRY" = 0 ]; then
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/nginx-t-new.out"
  py nginx-t-compare --before "$RECEIPTS/nginx-t-pre.out" --after "$RECEIPTS/nginx-t-new.out" --repo "$REPO"
  [ "$CAP_RC" -eq 0 ] || bad "nginx -t with quillfront (above)"
  test_fault nginx-t-new && bad "[test] fault injected after nginx -t"
else count_step helper; fi
step etc "before the reload: /etc/nginx as PRE listed it, plus quillfront's two paths and nothing else"
etc_state pre-reload
if [ "$DRY" = 0 ]; then
  py etc-compare --pre "$RECEIPTS/etc-pre.txt" --now "$RECEIPTS/etc-pre-reload.txt" --repo "$REPO" --act present
  [ "$CAP_RC" -eq 0 ] || bad "/etc/nginx changed since PRE in something that is not ours (above): this reload would ship it"
else count_step helper; fi
step reload "reload; confirmed when the master runs only new workers"
[ "$DRY" = 0 ] && RELOAD_ATTEMPTED=1
root_exec reload root-reload reload.sh 20
if [ "$DRY" = 0 ]; then
  has '^RELOAD-CONFIRMED' || bad "the reload was not confirmed"
  host_ro workers-post workers.sh
  POST_RUNNING="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WORKER \([0-9]*\) running .*$/\1/p' | sort)"
  SAME="$(printf '%s\n%s\n' "$PRE_RUNNING" "$POST_RUNNING" | grep . | sort | uniq -d | grep -c . || true)"
  [ "$(printf '%s\n' "$CAP_OUT" | sed -n 's/^MASTER //p')" = "$PRE_MASTER" ] || bad "the nginx master is not the one PRE read ($PRE_MASTER)"
  [ "$SAME" -eq 0 ] && [ -n "$POST_RUNNING" ] || bad "$SAME of the workers PRE read are still running"
  say "   master $PRE_MASTER; $(printf '%s\n' "$POST_RUNNING" | grep -c .) running workers, none of them one PRE read"
  test_hook AFTER_RELOAD
  test_fault reload && bad "[test] fault injected after the reload"
else count_step ro; fi

# ── (d) POST ────────────────────────────────────────────────────────────────
PHASE=post
step http "the new page and its files on both hosts (IPv4 and IPv6); the old site's paths a 301 to /; every co-tenant as at PRE"
if [ "$DRY" = 1 ]; then
  count_step probe-post; say "   [dry-run] not run: there is no new page to probe"
else
  probe post probe-post --pre "$RECEIPTS/pre.json" --out "$RECEIPTS/post.json"
  [ "$CAP_RC" -eq 0 ] || bad "the POST checks (above)"
  test_fault post && bad "[test] fault injected after the POST checks"
fi
step co-tenants "scripts/check-cotenants.sh again"
if [ "$MODE" = prod ] && [ "$DRY" = 0 ]; then
  run_bg cotenants /dev/null bash "$REPO/scripts/check-cotenants.sh"; CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC; show "$CAP_OUT"
  [ "$CAP_RC" -eq 0 ] || bad "check-cotenants.sh exits $CAP_RC after the change"
else
  count_step cotenants; say "   $( [ "$DRY" = 1 ] && echo '[dry-run] not run' || echo '[test] skipped')"
fi
step receipt "the quillmd vhost is still QUILLMD_VHOST_AFTER; quillfront is the declared file and link"
if [ "$DRY" = 0 ]; then
  host_ro inspect-post inspect.sh
  has "^VHOST 644 0 0 [0-9]* $QM_SHA\$" || bad "the quillmd vhost is no longer QUILLMD_VHOST_AFTER ($QM_SHA)"
  has "^QF-FILE present 644 0 0 [0-9]* $QF_SHA\$" && has "^QF-LINK $QF_FILE\$" || bad "quillfront's file or link is not what was declared"
  say "   quillmd vhost $QM_SHA (untouched); quillfront $QF_SHA; $QF_LINK -> $QF_FILE; release $WEB/releases/$SHA12"
else count_step ro; fi
step etc "after: /etc/nginx as PRE listed it, plus quillfront's two paths and nothing else"
etc_state post
if [ "$DRY" = 0 ]; then
  py etc-compare --pre "$RECEIPTS/etc-pre.txt" --now "$RECEIPTS/etc-post.txt" --repo "$REPO" --act present
  [ "$CAP_RC" -eq 0 ] || bad "/etc/nginx is not as PRE listed it, quillfront aside (above)"
else count_step helper; fi
PHASE=done
finish 0
