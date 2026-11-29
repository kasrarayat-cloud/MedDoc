#!/usr/bin/env bash
# ============================================================================
# THE QUILLMD FRONT PAGE UPDATE ACT: a new release of the page, nothing else (2026-11-29)
# ----------------------------------------------------------------------------
#   bash front/quillmd/deploy/act-update.sh [--dry-run] [--declaration <path>] <repo checkout root>
#   bash front/quillmd/deploy/act-update.sh --budget       (the time budget and the ceiling to name)
#
# The first act (act.sh, docs/foundation/mutations/20261129-quillmd-front-page.md) installed host
# nginx's quillfront, which serves quillmd.com and www.quillmd.com from /var/www/quillmd-front/current,
# a symlink to a release directory; it refuses to run again while quillfront exists. This act ships a
# new release of the page's files and changes NOTHING nginx reads: no file under /etc/nginx, no reload.
# It refuses when the checkout's quillfront is not the installed one byte for byte, which is also what
# happens when the page's inline script (and so its CSP hash) changed: that needs a vhost act, not this.
# It runs ONLY through the ruled-act door, from a clean checkout of the merge commit that lands its
# declaration:
#
#   RULED_ACT_MAX_SECS=<act-update.sh --budget> bash scripts/run-ruled-mutation.sh \
#     --declaration docs/foundation/mutations/20261129-quillmd-front-page-update-1.md \
#     -- bash front/quillmd/deploy/act-update.sh "$PWD"
#
# The release is named by its content: releases/<the first 12 hex digits of the site-tree sha256>, a
# row of the declaration's manifest, so a declaration committed in the same PR names it before the act.
# Every step is bounded and logged, run as a background job the act waits for (steps.sh):
#   (a) PRE    a private copy of HEAD's files (git archive) is what the act reads from here on; the
#              declaration's manifest equals it; the quillmd vhost is QUILLMD_VHOST_AFTER;
#              the installed quillfront file is the checkout's, its link the declared one; current links
#              to a release (the previous one), complete and root-owned, and it is the one the declaration
#              names, by name and site-tree; the new release is not current;
#              /etc/nginx listed (as this user) and the nginx workers read; the previous release served on
#              both hosts (IPv4, IPv6) with its bytes and headers, recorded; every co-tenant recorded;
#              check-cotenants.sh green
#   (b) STAGE  the site into releases/<new>/ (755/644 root:root), verified file by file, read back as
#              this user; an earlier attempt's releases/<new> or .staging-* moved aside into attic/
#   (c) SWAP   current -> releases/<new> by an atomic rename, only from releases/<prev>
#   (d) POST   every file of the new release on both hosts (IPv4, IPv6), its bytes, its headers equal to
#              PRE's; the old paths' 301s, /fonts/, the QuillMD hosts and every co-tenant as at PRE; the
#              public route; check-cotenants.sh; both nginx files byte-identical, /etc/nginx exactly as
#              PRE listed it (times included), the same nginx workers (no reload); releases/<prev> kept,
#              unchanged
#   (e) on any failure or signal after (c) began: current swapped back to releases/<prev> (only from
#              releases/<new>), the previous release confirmed served again, exit non-zero. A signal during
#              the rollback is ignored: it runs to its end (its steps keep their bounds)
#
# Exit: 0 done | 1 refused, nothing changed | 3 stopped in STAGE: current unchanged (the staged release
#       is inert) | 4 failed after (c) began, SWAPPED BACK | 5 the swap back did NOT complete, or the previous
#       release is not confirmed served with its own bytes after it: MANUAL ACTION (printed) | 64 usage
#
# A signal reaches the act only when it is sent to the act: the door runs it in timeout's own process group,
# so a Ctrl-C or a hangup of the door's terminal ends the door alone and the act runs on to its own end (done,
# or its own rollback). Run the door inside tmux; to stop the act, `kill -TERM <its pid>` (the pid in its
# receipts directory's name). Never signal timeout or its group: timeout then KILLs the act 15 s later.
# ============================================================================
# The whole act is one { } group: bash reads all of it before it runs any of it, so a write to this file
# during the act changes nothing that runs (bash otherwise reads a script as it goes).
{
SELF_SHA="$(sha256sum < "${BASH_SOURCE[0]}" 2>/dev/null | cut -d' ' -f1)"
set -uo pipefail
umask 022
export LC_ALL=C

USAGE="usage: bash front/quillmd/deploy/act-update.sh [--dry-run] [--declaration <path>] <repo checkout root> | --budget"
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
STEPS_SHA="$(sha256sum < "$SELF_DIR/steps.sh" 2>/dev/null | cut -d' ' -f1)"
. "$SELF_DIR/steps.sh" || { echo "🔴 cannot read $SELF_DIR/steps.sh"; exit 64; }
# the bytes sourced are the bytes hashed (PRE compares both hashes with HEAD's files, which the manifest pins)
[ "$STEPS_SHA" = "$(sha256sum < "$SELF_DIR/steps.sh" 2>/dev/null | cut -d' ' -f1)" ] || STEPS_SHA=changed-while-sourced

# ── this act's budget (the same mechanism as steps.sh's, its own table) ──────
# "<label>:<count>" per phase, in the order the act runs them; BOUND and step_worst are steps.sh's.
BOUND[fast-swap]=5
STEPS_u_pre="image:1 git:8 helper:5 ro:4 probe-pre:1 cotenants:1"
STEPS_u_stage="tar:1 root-stage:1 helper:2 ro:1"
STEPS_u_swap="root-swap:1"
STEPS_u_post="probe-post:1 cotenants:1 ro:4 helper:2"
STEPS_u_rollback="stop:1 root-swap:1 ro:1 probe-rollback:1"
STEPS_u_fast="stop:1 fast-swap:1"
u_need() { echo $(( $(phase_worst u_pre) + $(phase_worst u_stage) + $(phase_worst u_swap) + $(phase_worst u_post) + $(phase_worst u_rollback) + MARGIN )); }
u_need_c() { echo $(( $(phase_worst u_swap) + $(phase_worst u_post) + $(phase_worst u_rollback) + MARGIN )); }
u_ceiling() { local n; n=$(u_need); echo $(( (n + 59) / 60 * 60 )); }
u_budget_report() {
  local ph e
  echo "The update act's time budget (front/quillmd/deploy/act-update.sh; step bounds from steps.sh)"
  echo "  one step: its bound + ${K_LOCAL}s kill-after; a root step adds docker create ($C_CREATE + $K_LOCAL s) and the"
  echo "  removal it always waits for (up to $(gone_worst)s); a signal's stop of the running step: $(step_worst stop)s"
  for ph in u_pre u_stage u_swap u_post u_rollback u_fast; do
    local v="STEPS_$ph" parts=""
    for e in ${!v}; do parts="$parts ${e%:*} ${e#*:}x$(step_worst "${e%:*}");"; done
    printf '  %-9s %5ss  %s\n' "${ph#u_}" "$(phase_worst "$ph")" "$parts"
  done
  echo "  margin    ${MARGIN}s (the act's own shell between steps)"
  echo "  NEED   = pre + stage + swap + post + rollback + margin = $(u_need)s: below it the act refuses in PRE"
  echo "  NEED_C = swap + post + rollback + margin = $(u_need_c)s: (c) SWAP starts only while this much is left"
  echo "  fast rollback (a signal within 20 s of the ceiling): worst $(phase_worst u_fast)s (the swap back only)"
  echo "RULED_ACT_MAX_SECS=$(u_ceiling)"
}
if [ "$BUDGET_ONLY" = 1 ]; then u_budget_report; exit 0; fi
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
RUN="$REPO"       # what the helper's --repo reads: the checkout in a dry-run, the act's own copy of HEAD in a live run
HELPER="$DEPLOY/frontdeploy.py"
QF_FILE=/etc/nginx/sites-available/quillfront
QF_LINK=/etc/nginx/sites-enabled/quillfront
WEB=/var/www/quillmd-front
DEFAULT_DECL=docs/foundation/mutations/20261129-quillmd-front-page-update-1.md
T0=$(date +%s)
TS=$(date -u +%Y%m%dT%H%M%SZ)
CEILING="${RULED_ACT_MAX_SECS:-3600}"
case "$CEILING" in ''|*[!0-9]*) CEILING=3600 ;; esac
CEILING=$((10#$CEILING)); [ "$CEILING" -ge 1 ] || CEILING=3600
NEED="$(u_need)"; NEED_C="$(u_need_c)"

RECEIPTS=""; STEPDIR=""; PHASE=pre; STEP="start"; SWAPPED=0; ROLLING_BACK=0; FAST=0
DRY_PROBLEMS=0; FAILED_AT=""; CAP_OUT=""; CAP_RC=0; ROOT_STDIN=/dev/null; NEW=""; PREV=""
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
    0) echo "DONE: the new release serves quillmd.com and www.quillmd.com (current -> releases/$NEW; releases/$PREV kept)" ;;
    1) echo "REFUSED before any change: nothing has been changed" ;;
    3) echo "STOPPED before the swap: current still serves releases/${PREV:-?} (a staged release is inert)" ;;
    4) echo "FAILED after the swap began; SWAPPED BACK: current serves releases/${PREV:-?} again" ;;
    5) echo "FAILED and the rollback did NOT complete (the swap back, or the previous release confirmed served with its own bytes): MANUAL ACTION below" ;;
    *) echo "exit $1" ;;
  esac
}

budget_check_used() {  # the steps run against this act's budget table: a phase that ran more is a stale table
  local k ph lab e want
  for k in "${!USED[@]}"; do
    ph=${k%%:*}; lab=${k#*:}
    [ "$lab" = root-create ] && continue   # part of every root step's worst case
    [ "$ph" = rollback ] && [ "$FAST" = 1 ] && ph=fast
    local v="STEPS_u_$ph"; want=0
    for e in ${!v:-}; do [ "${e%:*}" = "$lab" ] && want=${e#*:}; done
    if [ "${USED[$k]}" -gt "$want" ]; then
      say "⚠️  BUDGET TABLE OUT OF DATE: phase $ph ran ${USED[$k]} '$lab' step(s), act-update.sh counts $want"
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
  [ -n "$RECEIPTS" ] && printf 'exit=%s\nmeaning=%s\nfailed_at=%s\nlast_step=%s\nhead=%s\ndeclaration=%s\ndeclaration_commit=%s\nelapsed=%ss\nrelease_new=%s\nrelease_prev=%s\nswapped=%s\n' \
    "$rc" "$(meaning "$rc")" "$FAILED_AT" "$PHASE / $STEP" "${HEAD_SHA:-}" "${RULED_MUTATION_DECLARATION:-}" "${RULED_MUTATION_DECL_COMMIT:-}" \
    "$(elapsed)" "$NEW" "$PREV" "$SWAPPED" > "$RECEIPTS/result.txt"
  say "════ RESULT: exit $rc: $(meaning "$rc")  (after $(elapsed)s; receipts: ${RECEIPTS:-none})"
  [ "$rc" -eq 0 ] || say "   the step that failed: ${FAILED_AT:-a signal or an unexpected stop in $PHASE / $STEP}"
  echo "__RULED_ACT_COMPLETE__"
  exit "$rc"
}

manual() {
  say "🔴🔴 MANUAL ACTION: the rollback did not complete ($*)."
  say "   The page is /var/www/quillmd-front/current, a symlink. The previous release is $WEB/releases/${PREV:-<prev>},"
  say "   kept untouched; the new one is $WEB/releases/${NEW:-<new>}. nginx needs no change and no reload."
  say "   Through the documented root route (docker run --rm --pid=host --security-opt apparmor=unconfined"
  say "   -v /:/host alpine:3 chroot /host /bin/sh -c '...'), first read it:"
  say "     readlink $WEB/current; ls -l $WEB/releases"
  say "   If it reads releases/${PREV:-<prev>} already, the swap back was done and what failed is the check after it"
  say "   (above: a file of releases/${PREV:-<prev>} not served as PRE found it): stop and ask."
  say "   Then, only if current -> releases/${NEW:-<new>} (anything else is somebody else's state: stop and ask):"
  say "     ln -s releases/${PREV:-<prev>} $WEB/.current-manual-$TS && mv -T $WEB/.current-manual-$TS $WEB/current"
  say "   and confirm: https://quillmd.com/ answers releases/${PREV:-<prev>}'s index.html (its sha256 in the receipts'"
  say "   prev-listing.txt); bash scripts/check-cotenants.sh exits 0."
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
    stage) say "🔴 FAILED ($STEP): $*"; say "   current was not touched: it still serves releases/${PREV:-?}."; finish 3 ;;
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
    say "⚠️  signal $1 during the rollback: ignored, the rollback goes on"; return 0
  fi
  say "⚠️  signal $1 during $PHASE / $STEP ($(elapsed)s in, the ceiling at ${CEILING}s)"
  stop_step
  [ -n "$STOP_PROBLEM" ] && say "🔴 $STOP_PROBLEM"
  [ "$DRY" = 1 ] && finish 1
  case "$PHASE" in
    pre) finish 1 ;;
    stage) [ -n "$STOP_PROBLEM" ] && say "   the stopped step may have left a partial release in $WEB/releases (inert: current does not point at it)"; finish 3 ;;
    swap|post)
      if [ "$SWAPPED" = 0 ]; then say "   current was not swapped yet"; PHASE=stage; finish 3; fi
      if [ "$(left)" -le 20 ]; then FAST=1; say "   within 20 s of the door's ceiling: the fast rollback (the swap back only, no HTTP checks)"; fi
      [ -n "$STOP_PROBLEM" ] && manual "the stopped step could not be confirmed gone: $STOP_PROBLEM"
      rollback "signal $1 during $STEP" ;;
    done) finish 0 ;;
    *) manual "signal $1 in an unexpected phase ($PHASE)" ;;
  esac
}
trap 'on_signal TERM' TERM; trap 'on_signal INT' INT; trap 'on_signal HUP' HUP

# ── the ways to reach the host (the first act's) ────────────────────────────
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
if [ "$MODE" = prod ]; then
  ROUTE_IMAGE=alpine:3
  ROUTE_ARGS=(--pid=host --security-opt apparmor=unconfined -v /:/host)
  ROUTE_ENTRY=(chroot /host /bin/sh -c)
else
  ROUTE_IMAGE="${ACT_TEST_ROUTE_IMAGE:-nginx:1.24.0-alpine}"
  ROUTE_ARGS=(--volumes-from "${ACT_TEST_CONTAINER:-none}" --pid="container:${ACT_TEST_CONTAINER:-none}")
  ROUTE_ENTRY=(/bin/sh -c)
fi
# root_exec: ROOT. One named container per step (steps.sh root_route_exec). Skipped (printed) in --dry-run.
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
  local name; name="qf-upd-$(printf '%s' "$TS" | tr 'A-Z' 'a-z')-$$-$STEP_SEQ-$label"
  say "   root step $STEP_SEQ: root/$file${*:+ $*} (container $name, bounded $(bound_of "$blabel")s)"
  local inf="$ROOT_STDIN"; ROOT_STDIN=/dev/null
  root_route_exec "$name" "$blabel" "$inf" "$script" "qf-$label" "$@"
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  if [ "$CAP_RC" -eq 124 ] || [ "$CAP_RC" -eq 137 ]; then CAP_OUT="$CAP_OUT
[the root step outran its $(bound_of "$blabel")s bound and was stopped]"; fi
  if [ "$ROUTE_GONE" = 1 ]; then CAP_OUT="$CAP_OUT
[container $name gone: docker ps -a lists no such name]"
  else CAP_OUT="$CAP_OUT
[container $name NOT confirmed gone]"; fi
  receipt "$STEP_SEQ-$label.txt" "$CAP_OUT"
  if [ "${ROOT_QUIET:-0}" = 1 ]; then
    show "$(printf '%s\n' "$CAP_OUT" | grep -vE '^(F|D) ' ; printf '(%d listing lines: receipts %s)' "$(printf '%s\n' "$CAP_OUT" | grep -cE '^(F|D) ')" "$STEP_SEQ-$label.txt")"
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
  run_bg "$lab" /dev/null "${PY[@]}" probe --repo "$RUN" --phase "$ph" --conf-dir "$CONF_DIR" --deadline-secs "$((secs - 30))" "$@"
  CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC
  show "$CAP_OUT"
  return 0
}
# a helper whose input is a step's output: in a dry-run (no receipts) through process substitution
py_on() {  # py_on <text> <helper args with @IN@ for the text's file> -> CAP_OUT, CAP_RC
  local text="$1"; shift
  local -a args=() x
  if [ -n "$RECEIPTS" ]; then
    local f; f="$(mktemp "$RECEIPTS/in-XXXXXX")"; printf '%s\n' "$text" > "$f"
    for x in "$@"; do args+=("${x//@IN@/$f}"); done
    py "${args[@]}"
  else
    count_step helper
    CAP_OUT="$(timeout -k 5 30 "${PY[@]}" "${@//@IN@//dev/stdin}" <<<"$text" 2>&1)"; CAP_RC=$?
    show "$CAP_OUT"
  fi
  return 0
}

# ── the rollback (e): the swap back ─────────────────────────────────────────
rollback() {
  # From here the rollback runs to its end: TERM, INT and HUP are ignored. Its steps keep their bounds.
  trap '' TERM INT HUP
  [ "$ROLLING_BACK" = 1 ] && manual "a failure inside the rollback: $*"
  ROLLING_BACK=1; PHASE=rollback
  say "⏪ ROLLBACK, because: $*"
  say "   TERM, INT and HUP are ignored from here until the rollback ends"
  test_hook BEFORE_ROLLBACK
  local r_swap=root-swap
  [ "$FAST" = 1 ] && r_swap=fast-swap
  step swap-back "current back to releases/$PREV (only from releases/$NEW; already releases/$PREV: nothing to undo)"
  root_exec swap-back "$r_swap" swap-from.sh "$NEW" "$PREV"
  has "^SWAP-OK current -> releases/$PREV" || manual "the swap back did not complete (see its output above)"
  if [ "$FAST" = 1 ]; then
    say "⚠️  fast rollback (a signal at the ceiling): the HTTP checks were skipped. Check https://quillmd.com/ serves releases/$PREV."
    finish 4
  fi
  step read-back "current, read back as this user"
  host_ro inspect-rollback inspect.sh
  has "^WEB-CURRENT releases/$PREV\$" || manual "current does not read releases/$PREV after the swap back"
  step http "the previous release served again on both hosts, every co-tenant as at PRE"
  probe update-rollback probe-rollback --pre "$RECEIPTS/pre.json" --prev-listing "$RECEIPTS/prev-listing.txt" --out "$RECEIPTS/rollback.json"
  case "$CAP_RC" in
    0) finish 4 ;;
    3) say "⚠️  every file of the previous release is served again with its own bytes on both hosts, but a row above differs from PRE: THE FINDING, read it"; finish 4 ;;
    *) manual "a file of the previous release is not served with its own bytes after the swap back, or that could not be checked (above)" ;;
  esac
}

# ============================================================================
say "════ QuillMD front page UPDATE act: $( [ "$DRY" = 1 ] && echo 'DRY-RUN, writes nothing' || echo 'LIVE' ), mode $MODE"
say "   checkout $REPO"
if [ "$DRY" = 0 ]; then
  RECEIPTS="${ACT_RECEIPTS_DIR:-$HOME/quillmd-front-act}/$TS-$$-update"
  mkdir -p -m 700 "$RECEIPTS" "$RECEIPTS/steps" || { echo "🔴 cannot create the receipts directory $RECEIPTS"; exit 1; }
  STEPDIR="$RECEIPTS/steps"
  say "   receipts: $RECEIPTS"
fi

# ── (a) PRE ─────────────────────────────────────────────────────────────────
PHASE=pre
step tools "the tools this act needs, and that this act-update.sh is the checkout's"
for t in python3 git tar sha256sum timeout sed grep awk mktemp; do command -v "$t" >/dev/null 2>&1 || bad "missing tool: $t"; done
[ "$SELF_DIR" = "$DEPLOY" ] || bad "this act-update.sh ($SELF_DIR) is not the checkout's ($DEPLOY)"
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
for f in "$HELPER" "$DEPLOY/steps.sh" "$DEPLOY/root/lib.sh" "$DEPLOY/root/stage-update.sh" "$DEPLOY/root/swap-from.sh" \
         "$DEPLOY/nginx/quillfront" "$DEPLOY/nginx/quillmd.baseline" "$SITE/index.html" "$REPO/cpt-studio/ops/install.py"; do
  [ -f "$f" ] || bad "missing in the checkout: ${f#"$REPO"/}"
done

step checkout "a clean git checkout, run from inside the door"
git_q rev-parse --verify HEAD; HEAD_SHA="$(printf '%s' "$CAP_OUT" | head -n 1)"
[ "$CAP_RC" -eq 0 ] && [ "${#HEAD_SHA}" -eq 40 ] || { bad "not a git checkout with a HEAD: $REPO"; HEAD_SHA=0000000000000000000000000000000000000000; }
git_q rev-parse --show-toplevel; TOP="$(printf '%s' "$CAP_OUT" | head -n 1)"
[ "$TOP" = "$REPO" ] || bad "$REPO is not the top of its git checkout ($TOP)"
git_q status --porcelain --untracked-files=no; D1="$CAP_OUT"; R1=$CAP_RC
git_q status --porcelain --untracked-files=all -- front/quillmd scripts docs/foundation/mutations cpt-studio/ops; D2="$CAP_OUT"; R2=$CAP_RC
[ "$R1" -eq 0 ] && [ "$R2" -eq 0 ] || bad "git status failed"
DIRTY="$(printf '%s\n%s\n' "$D1" "$D2" | grep . | sort -u | head -n 5 || true)"
[ -z "$DIRTY" ] || bad "the checkout is not clean: $(printf '%s' "$DIRTY" | tr '\n' ';')"
say "   HEAD $HEAD_SHA"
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
say "   declaration $DECL_REL, committed in ${RULED_MUTATION_DECL_COMMIT:-(a dry-run: not inside the door)}"

# The act reads the checkout ONCE. In a live run, from here on it reads its own copy of the commit it runs from,
# taken from git's objects (not the working tree) into its private receipts: check-decl below judges that copy, and
# every later read (the helper, the root steps' scripts, the tar of the site, the bytes the listings and the probes
# expect, the co-tenant check, the declaration's previous release) is of the bytes it judged. A write to the
# checkout during the act (another session, an editor) changes nothing the act reads or ships. The dry-run writes
# nothing, so it reads the checkout itself.
if [ "$DRY" = 0 ]; then
  step snapshot "a private copy of HEAD's files the act reads (git archive of the commit, not the working tree)"
  RUN="$RECEIPTS/checkout"; DECL_IN="${DECL_PATH#"$REPO"/}"
  case "$DECL_IN" in /*) bad "the declaration $DECL_REL is not inside the checkout $REPO" ;; esac
  mkdir -m 700 "$RUN" || bad "cannot create $RUN"
  run_bg git /dev/null bash -o pipefail -c 'git -C "$1" archive --format=tar "$2" -- front/quillmd/deploy/act-update.sh front/quillmd/deploy/steps.sh front/quillmd/deploy/frontdeploy.py front/quillmd/deploy/root front/quillmd/deploy/nginx front/quillmd/site scripts/check-cotenants.sh cpt-studio/ops/install.py "$3" | tar -x -C "$4"' \
    qf-snapshot "$REPO" "$HEAD_SHA" "$DECL_IN" "$RUN"
  [ "$BG_RC" -eq 0 ] || bad "cannot copy $HEAD_SHA into $RUN: $(printf '%s' "$BG_OUT" | tail -n 2 | tr '\n' ' ')"
  DEPLOY="$RUN/front/quillmd/deploy"; SITE="$RUN/front/quillmd/site"; HELPER="$DEPLOY/frontdeploy.py"; PY=(python3 -I -B "$HELPER")
  DECL_PATH="$RUN/$DECL_IN"
  [ -f "$DECL_PATH" ] && [ -f "$HELPER" ] && [ -d "$SITE" ] || bad "the copy of $HEAD_SHA in $RUN is incomplete"
  say "   from here the act reads only its copy of $HEAD_SHA ($RUN), never the checkout"
fi
# the act-update.sh that runs (one { } group, read whole as it started) and the steps.sh it sourced are HEAD's files,
# which check-decl below compares with the manifest's program rows
[ "$SELF_SHA" = "$(sha256sum < "$DEPLOY/act-update.sh" 2>/dev/null | cut -d' ' -f1)" ] \
  || bad "the act-update.sh that runs (sha256 ${SELF_SHA:-unread}) is not the one in $DEPLOY: the checkout changed as the act started"
[ "$STEPS_SHA" = "$(sha256sum < "$DEPLOY/steps.sh" 2>/dev/null | cut -d' ' -f1)" ] \
  || bad "the steps.sh this act sourced (sha256 $STEPS_SHA) is not the one in $DEPLOY: the checkout changed as the act started"

step budget "the door's ceiling covers the act's worst case (act-update.sh's table)"
say "   RULED_ACT_MAX_SECS=$CEILING; the act needs $NEED (every step's bound, a full rollback, the margin); (c) needs $NEED_C left"
if [ "$DRY" = 0 ] && [ "$CEILING" -lt "$NEED" ]; then
  if [ "$MODE" = test ] && [ -n "${ACT_TEST_IGNORE_BUDGET:-}" ]; then say "   [test] the budget is ignored (ACT_TEST_IGNORE_BUDGET)"
  else bad "RULED_ACT_MAX_SECS=$CEILING is below what this act needs to finish and roll back ($NEED): run it with RULED_ACT_MAX_SECS=$(u_ceiling)"; fi
fi

step manifest "the declaration's update manifest equals this checkout; the site, its CSP and quillfront agree"
py check-site --repo "$RUN"
[ "$CAP_RC" -eq 0 ] || bad "check-site refuses this site (above)"
py check-decl --repo "$RUN" --kind update --declaration "$DECL_PATH"
[ "$CAP_RC" -eq 0 ] || bad "the declaration's update manifest is not this checkout (above)"
run_bg helper /dev/null "${PY[@]}" manifest --repo "$RUN" --kind update; MANIFEST_OUT="$BG_OUT"
receipt manifest.txt "$MANIFEST_OUT"
mrow() { printf '%s\n' "$MANIFEST_OUT" | awk -v k="$1" '$1==k {sub("sha256=","",$2); print $2; exit}'; }
QM_SHA="$(mrow quillmd-vhost)"; QF_SHA="$(mrow quillfront)"; TREE="$(mrow site-tree)"; REL_PATH="$(mrow release)"
NEW="${REL_PATH##*/}"
[ "${#QM_SHA}" -eq 64 ] && [ "${#QF_SHA}" -eq 64 ] && [ "${#TREE}" -eq 64 ] || bad "cannot read the manifest's sha256 values"
case "$NEW" in [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]) ;;
  *) bad "the manifest's release row does not name a release (${REL_PATH:-none})" ;; esac
[ "$NEW" = "${TREE:0:12}" ] || bad "the manifest's release ($NEW) is not the first 12 hex digits of its site-tree ($TREE)"
[ "$REL_PATH" = "$WEB/releases/$NEW" ] || bad "the manifest's release is not under $WEB/releases ($REL_PATH)"
say "   the new release: $WEB/releases/$NEW (site-tree $TREE)"
say "   must stay: the quillmd vhost $QM_SHA; quillfront $QF_SHA and its link"

step cpt-pin "CPT Studio's installer pins the quillmd vhost: it must be its QUILLMD_VHOST_AFTER"
py cpt-pin --repo "$RUN"
CPT_AFTER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^QUILLMD_VHOST_AFTER //p')"
[ "$CAP_RC" -eq 0 ] && [ "$CPT_AFTER" = "$QM_SHA" ] || bad "cpt-studio/ops/install.py's QUILLMD_VHOST_AFTER (${CPT_AFTER:-unread}) is not the manifest's quillmd-vhost ($QM_SHA)"

if [ "$MODE" = prod ]; then CONF_DIR=/etc/nginx/sites-enabled
else CONF_DIR="${ACT_TEST_CONF_DIR:?ACT_TEST_CONF_DIR is required in test mode}"; fi

step live-state "the quillmd vhost is QUILLMD_VHOST_AFTER; the installed quillfront is the checkout's, its link the declared one; current links to a release that is not the new one"
host_ro inspect inspect.sh
show "$CAP_OUT"
[ "$CAP_RC" -eq 0 ] && has '^INSPECT-DONE$' || bad "cannot read the live state"
has "^VHOST 644 0 0 [0-9]* $QM_SHA\$" || bad "the quillmd vhost is not QUILLMD_VHOST_AFTER (644 root:root, sha256 $QM_SHA)"
has '^ENABLED \.\./sites-available/quillmd$' || bad "sites-enabled/quillmd is not the symlink ../sites-available/quillmd"
if ! has "^QF-FILE present 644 0 0 [0-9]* $QF_SHA\$"; then
  bad "the installed $QF_FILE is not the checkout's quillfront ($(printf '%s\n' "$CAP_OUT" | sed -n 's/^QF-FILE //p'); the checkout's is $QF_SHA). This act changes no nginx file: a page whose CSP or locations differ from the installed quillfront needs a vhost act (README, A new release of the page)"
fi
has "^QF-LINK $QF_FILE\$" || bad "$QF_LINK is not the link to $QF_FILE ($(printf '%s\n' "$CAP_OUT" | sed -n 's/^QF-LINK //p'))"
has '^WEB present$' || bad "$WEB is not a plain directory"
PREV="$(printf '%s\n' "$CAP_OUT" | sed -n 's|^WEB-CURRENT releases/\([0-9a-f]\{12\}\)$|\1|p')"
[ -n "$PREV" ] || bad "$WEB/current does not link to a release directory ($(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-CURRENT //p'))"
[ "$PREV" != "$NEW" ] || bad "the new release releases/$NEW is already current: nothing to do"
has "^WEB-RELEASE D $PREV\$" || bad "releases/$PREV (what current links to) is not a directory"
OTHER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-TOP //p' | grep -vxE 'D releases|L current|D attic|L \.current-[0-9]{8}T[0-9]{6}Z-[0-9]+' || true)
$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WEB-RELEASE //p' | grep -vxE 'D [0-9a-f]{12}|D \.staging-[0-9a-f]{12}-[0-9]{8}T[0-9]{6}Z-[0-9]+' || true)"
OTHER="$(printf '%s\n' "$OTHER" | grep . || true)"
[ -z "$OTHER" ] || bad "$WEB holds something that is not a release or an act's own ($(printf '%s' "$OTHER" | tr '\n' ';')): not ours, not touched"
if has "^WEB-RELEASE D $NEW\$"; then say "   releases/$NEW exists (an earlier attempt's, never served: current is releases/$PREV): STAGE moves it aside"; fi
say "   current -> releases/$PREV (the previous release, kept by this act; a rollback swaps back to it)"

step previous "the previous release, listed as this user: complete, root-owned, dirs 755, files 644"
host_ro list-prev list.sh "$PREV"
PREV_LISTING="$CAP_OUT"
receipt prev-listing.txt "$PREV_LISTING"
[ "$CAP_RC" -eq 0 ] && has '^LIST-DONE$' || bad "cannot list releases/$PREV"
py_on "$PREV_LISTING" release-check --listing @IN@
[ "$CAP_RC" -eq 0 ] || bad "releases/$PREV is not a complete release (above): a rollback could not swap back to it"
# ... and it is the release the declaration names in its Baseline: the same name, and the same site-tree (every
# file name and every byte). Anything else (current moved since the declaration was written: a rollback by hand,
# another update) is a host this declaration does not describe: its rollback target and its manual rollback would
# both be wrong.
PREV_TREE="$(printf '%s\n' "$CAP_OUT" | sed -n 's/.*; site-tree sha256 \([0-9a-f]\{64\}\).*/\1/p' | head -n 1)"
DECL_PREV="$(sed -n 's|^<!-- quillmd-front-previous: releases/\([0-9a-f]\{12\}\) site-tree=\([0-9a-f]\{64\}\) -->$|\1 \2|p' "$DECL_PATH")"
[ "$(printf '%s\n' "$DECL_PREV" | grep -c .)" -eq 1 ] \
  || bad "the declaration does not name the previous release exactly once (a line <!-- quillmd-front-previous: releases/<12 hex> site-tree=<sha256> -->)"
[ "$DECL_PREV" = "$PREV $PREV_TREE" ] \
  || bad "current -> releases/$PREV (site-tree ${PREV_TREE:-unread}), but the declaration's Baseline is releases/${DECL_PREV% *} (site-tree ${DECL_PREV#* }): not the declared host"
say "   releases/$PREV is the declared previous release (site-tree $PREV_TREE)"

step etc "every entry under /etc/nginx as it is now (as this user: types, modes, owners, sizes, times)"
host_ro etc-pre etc-state.sh nosha
ETC_PRE="$CAP_OUT"
receipt etc-pre.txt "$ETC_PRE"
{ [ "$CAP_RC" -eq 0 ] && has '^ETC-STATE-DONE$' && ! has '^E-UNREADABLE'; } || bad "the listing of /etc/nginx did not complete"
say "   $(printf '%s\n' "$ETC_PRE" | grep -c '^E ') entries"

step workers "the nginx master and its workers now (POST must find the same: this act never reloads)"
host_ro workers-pre workers.sh
[ "$CAP_RC" -eq 0 ] && has '^WORKERS-DONE rc=0$' || { show "$CAP_OUT"; bad "cannot read the nginx master and workers"; }
WORKERS_PRE="$CAP_OUT"
receipt workers-pre.txt "$WORKERS_PRE"
PRE_MASTER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^MASTER //p')"
PRE_RUNNING="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WORKER \([0-9]*\) running .*$/\1/p' | sort | tr '\n' ' ')"
say "   master $PRE_MASTER, $(printf '%s\n' "$CAP_OUT" | grep -c '^WORKER [0-9]* running') running workers"

step http "the previous release served on both hosts (its bytes and headers, recorded); every co-tenant recorded"
if [ "$DRY" = 1 ]; then
  count_step probe-pre
  CAP_OUT="$(timeout -k 5 "$(bound_of probe-pre)" "${PY[@]}" probe --repo "$RUN" --phase update-pre --conf-dir "$CONF_DIR" \
    --deadline-secs "$(( $(bound_of probe-pre) - 30 ))" --prev-listing /dev/stdin <<<"$PREV_LISTING" 2>&1)"; CAP_RC=$?
  show "$CAP_OUT"
else
  probe update-pre probe-pre --prev-listing "$RECEIPTS/prev-listing.txt" --out "$RECEIPTS/pre.json"
fi
[ "$CAP_RC" -eq 0 ] || bad "the hosts do not serve releases/$PREV as declared (above)"

step co-tenants "scripts/check-cotenants.sh (the public names, through DNS)"
if [ "$MODE" = prod ] && [ "$DRY" = 0 ]; then
  run_bg cotenants /dev/null bash "$RUN/scripts/check-cotenants.sh"; CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC; show "$CAP_OUT"
  [ "$CAP_RC" -eq 0 ] || bad "check-cotenants.sh exits $CAP_RC before anything changed"
elif [ "$DRY" = 1 ]; then
  count_step cotenants; say "   [dry-run] not run (it writes a temporary file); the probe above asked the same hosts through this nginx"
else
  count_step cotenants; say "   [test] skipped: it probes the public hosts, not the test container"
fi
test_hook AFTER_PRE
say "   PRE complete after $(elapsed)s"

# ── (b) STAGE ───────────────────────────────────────────────────────────────
PHASE=stage
step copy "front/quillmd/site -> $WEB/releases/$NEW/ (dirs 755, files 644, root:root); current not touched"
if [ "$DRY" = 0 ]; then
  run_bg tar /dev/null tar -C "$SITE" --sort=name --owner=0 --group=0 --numeric-owner -cf "$RECEIPTS/site.tar" .
  [ "$BG_RC" -eq 0 ] || bad "cannot pack the site"
  ROOT_STDIN="$RECEIPTS/site.tar"
else count_step tar; fi
ROOT_QUIET=1
root_exec stage root-stage stage-update.sh "$NEW" "$PREV" "$TS"
if [ "$DRY" = 0 ]; then
  { [ "$CAP_RC" -eq 0 ] && has '^STAGE-LISTED$'; } || bad "the stage step did not complete"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/stage-listing.txt"
  py verify-listing --repo "$RUN" --listing "$RECEIPTS/stage-listing.txt" --root-line
  [ "$CAP_RC" -eq 0 ] || bad "the release directory is not the checkout's site, file for file"
  step verify "every file again, read back as this user (what the nginx workers will read)"
  host_ro list-new list.sh "$NEW"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/new-listing.txt"
  py verify-listing --repo "$RUN" --listing "$RECEIPTS/new-listing.txt" --root-line
  [ "$CAP_RC" -eq 0 ] || bad "the read-back of releases/$NEW is not the checkout's site"
else count_step helper; count_step helper; count_step ro; fi
test_hook AFTER_STAGE

# ── (c) SWAP ────────────────────────────────────────────────────────────────
PHASE=swap
step budget "time left under the door's ceiling covers the swap, POST and a full rollback"
if [ "$DRY" = 0 ] && [ "$(left)" -lt "$NEED_C" ]; then
  if [ "$MODE" = test ] && [ -n "${ACT_TEST_IGNORE_BUDGET:-}" ]; then say "   [test] the budget is ignored (ACT_TEST_IGNORE_BUDGET)"
  else PHASE=stage; bad "only $(left)s left under RULED_ACT_MAX_SECS=$CEILING; the swap needs $NEED_C to finish or roll back"; fi
fi
say "   $( [ "$DRY" = 1 ] && echo "(dry-run)" || echo "$(left)s left, $NEED_C needed")"
step swap "current -> releases/$NEW, by an atomic rename, only from releases/$PREV"
test_hook BEFORE_SWAP
[ "$DRY" = 0 ] && SWAPPED=1
root_exec swap root-swap swap-from.sh "$PREV" "$NEW"
if [ "$DRY" = 0 ]; then
  has "^SWAP-OK current -> releases/$NEW" || bad "current was not pointed at releases/$NEW"
  test_hook AFTER_SWAP
  test_fault swap && bad "[test] fault injected after the swap"
fi

# ── (d) POST ────────────────────────────────────────────────────────────────
PHASE=post
step http "the new release on both hosts (IPv4 and IPv6), its bytes and headers as PRE's; the old paths, the QuillMD hosts and every co-tenant as at PRE"
if [ "$DRY" = 1 ]; then
  count_step probe-post; say "   [dry-run] not run: there is no new release to probe"
else
  probe update-post probe-post --pre "$RECEIPTS/pre.json" --prev-listing "$RECEIPTS/prev-listing.txt" --out "$RECEIPTS/post.json"
  [ "$CAP_RC" -eq 0 ] || bad "the POST checks (above)"
  test_fault post && bad "[test] fault injected after the POST checks"
fi
step co-tenants "scripts/check-cotenants.sh again"
if [ "$MODE" = prod ] && [ "$DRY" = 0 ]; then
  run_bg cotenants /dev/null bash "$RUN/scripts/check-cotenants.sh"; CAP_OUT="$BG_OUT"; CAP_RC=$BG_RC; show "$CAP_OUT"
  [ "$CAP_RC" -eq 0 ] || bad "check-cotenants.sh exits $CAP_RC after the change"
else
  count_step cotenants; say "   $( [ "$DRY" = 1 ] && echo '[dry-run] not run' || echo '[test] skipped')"
fi
step receipt "both nginx files byte-identical; current -> releases/$NEW; releases/$PREV kept"
if [ "$DRY" = 0 ]; then
  host_ro inspect-post inspect.sh
  has "^VHOST 644 0 0 [0-9]* $QM_SHA\$" || bad "the quillmd vhost is no longer QUILLMD_VHOST_AFTER ($QM_SHA)"
  has "^QF-FILE present 644 0 0 [0-9]* $QF_SHA\$" && has "^QF-LINK $QF_FILE\$" || bad "quillfront's file or link is no longer the declared one"
  has "^WEB-CURRENT releases/$NEW\$" || bad "current does not read releases/$NEW"
  has "^WEB-RELEASE D $PREV\$" || bad "releases/$PREV is gone"
  say "   quillmd vhost $QM_SHA and quillfront $QF_SHA untouched; current -> releases/$NEW; releases/$PREV kept"
else count_step ro; say "   [dry-run] not run"; fi
step previous "the previous release, listed again: unchanged (a rollback is one swap)"
if [ "$DRY" = 0 ]; then
  host_ro list-prev-post list.sh "$PREV"
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/prev-listing-post.txt"
  py same-listing --a "$RECEIPTS/prev-listing.txt" --b "$RECEIPTS/prev-listing-post.txt"
  [ "$CAP_RC" -eq 0 ] || bad "releases/$PREV changed during the act (above)"
else count_step ro; count_step helper; say "   [dry-run] not run"; fi
step workers "the same nginx master and workers as PRE: nothing reloaded nginx"
if [ "$DRY" = 0 ]; then
  host_ro workers-post workers.sh
  POST_MASTER="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^MASTER //p')"
  POST_RUNNING="$(printf '%s\n' "$CAP_OUT" | sed -n 's/^WORKER \([0-9]*\) running .*$/\1/p' | sort | tr '\n' ' ')"
  receipt workers-post.txt "$CAP_OUT"
  { [ "$POST_MASTER" = "$PRE_MASTER" ] && [ "$POST_RUNNING" = "$PRE_RUNNING" ] && [ -n "$POST_RUNNING" ]; } \
    || bad "the nginx master or its running workers are not the ones PRE read (master $PRE_MASTER -> ${POST_MASTER:-none}): nginx was reloaded or restarted during the act"
  say "   master $POST_MASTER and the same $(printf '%s' "$POST_RUNNING" | wc -w) running workers as PRE: no reload"
else count_step ro; say "   [dry-run] not run"; fi
step etc "/etc/nginx exactly as PRE listed it, the times included"
if [ "$DRY" = 0 ]; then
  host_ro etc-post etc-state.sh nosha
  printf '%s\n' "$CAP_OUT" > "$RECEIPTS/etc-post.txt"
  py etc-same --pre "$RECEIPTS/etc-pre.txt" --now "$RECEIPTS/etc-post.txt"
  [ "$CAP_RC" -eq 0 ] || bad "/etc/nginx changed during the act (above): not by this act, which writes nothing there"
else count_step ro; count_step helper; say "   [dry-run] not run"; fi
PHASE=done
finish 0
}   # the end of the { } group that holds the whole act (see its top)
