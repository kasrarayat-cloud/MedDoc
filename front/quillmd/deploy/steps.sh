# steps.sh - sourced by act.sh (bash): how the act runs a step, and its time budget.
#
# A STEP is any command the act runs that can take time. It is started in the background under
# `timeout -k`, its pid kept, and waited for with `wait`:
#     timeout -k 5 <bound> cmd... <in >out 2>&1 &  STEP_PID=$!;  wait "$STEP_PID"
# because bash runs a trap only between commands: a foreground command holds a trapped TERM until
# it returns, while `wait` returns at once and lets the trap run. `timeout` puts each step in a
# process group of its own (it is the group's leader), so act.sh's on_signal stops exactly that
# step with `kill -- -<pid>` before it rolls back.
#
# A ROOT step is one named container per step, through the documented route:
#     docker create --name <it> --rm -i --pull=never --network none <route> <image> <entry> <script>
#     docker start -a -i <it>                       (bounded like any step)
# then, whatever happened (done, failed, outran its bound, or stopped by a signal),
#     docker rm -f <it>, until `docker ps -a --filter name=^/<it>$` lists nothing
# So the container exists, by name, before the bound starts, and once the step returns it no
# longer exists: no part of that step can run later. A `docker ps` that fails is never read as
# "gone".
#
# THE BUDGET. Every step names a bound label below; BOUND gives its seconds and STEPS_<phase> how
# many steps of each label the phase runs (act.sh counts them as it goes and says so at the end if
# it ran more than this table holds). One step's worst case is its bound plus timeout's kill-after
# plus, for a root step, the create and the removal; a phase's is the sum over its steps; the act
# refuses a ceiling below NEED (every phase, a full rollback, MARGIN), and starts (c) VHOST only
# while what is left covers VHOST, POST and a full rollback (NEED_C). `act.sh --budget` prints it all.

K_LOCAL=5        # timeout's kill-after, every step
C_CREATE=10      # docker create
C_RM=8           # docker rm -f, one try
C_PS=5           # docker ps -a --filter, one try (kill-after 2)
C_GONE=12        # how long to keep trying until docker lists no such container
STOP_GRACE=3     # a step stopped by a signal: TERM, then KILL after this
MARGIN=120       # the act's own shell between steps, over the whole run

declare -A BOUND=(
  [image]=15 [git]=15 [helper]=30 [ro]=15 [tar]=60
  [probe-pre]=240 [probe-post]=240 [probe-rollback]=180 [cotenants]=120
  [root-create]=$C_CREATE
  [root-nginx-t]=30 [root-etc]=60 [root-stage]=60 [root-swap]=15 [root-install]=30 [root-reload]=45 [root-restore]=30
  [fast-restore]=5 [fast-nginx-t]=5 [fast-reload]=8
)
# "<label>:<count>" per phase, in the order the act runs them
STEPS_pre="image:1 git:7 helper:7 ro:3 root-nginx-t:1 root-etc:1 probe-pre:1 cotenants:1"
STEPS_stage="tar:1 root-stage:1 helper:2 ro:1 root-swap:1"
STEPS_vhost="tar:1 root-install:1 root-nginx-t:1 helper:2 root-etc:1 root-reload:1 ro:1"
STEPS_post="probe-post:1 cotenants:1 ro:1 root-etc:1 helper:1"
STEPS_rollback="stop:1 root-restore:1 root-nginx-t:1 helper:2 root-etc:1 root-reload:1 probe-rollback:1"
STEPS_fast="stop:1 fast-restore:1 fast-nginx-t:1 fast-reload:1"

gone_worst() { echo $(( C_GONE + C_RM + K_LOCAL + C_PS + 2 + 1 )); }
step_worst() {  # step_worst <label>: one step's worst case, seconds
  case "$1" in
    stop) echo $(( STOP_GRACE + 1 + $(gone_worst) )) ;;
    root-*|fast-*) echo $(( C_CREATE + K_LOCAL + ${BOUND[$1]} + K_LOCAL + $(gone_worst) )) ;;
    *) echo $(( ${BOUND[$1]} + K_LOCAL )) ;;
  esac
}
phase_worst() {  # phase_worst <phase>
  local v="STEPS_$1" e sum=0
  for e in ${!v}; do sum=$(( sum + ${e#*:} * $(step_worst "${e%:*}") )); done
  echo "$sum"
}
budget_need() { echo $(( $(phase_worst pre) + $(phase_worst stage) + $(phase_worst vhost) + $(phase_worst post) + $(phase_worst rollback) + MARGIN )); }
budget_need_c() { echo $(( $(phase_worst vhost) + $(phase_worst post) + $(phase_worst rollback) + MARGIN )); }
budget_ceiling() { local n; n=$(budget_need); echo $(( (n + 59) / 60 * 60 )); }
budget_report() {
  local ph e
  echo "The act's time budget (front/quillmd/deploy/steps.sh): worst case of every step it can run"
  echo "  one step: its bound + ${K_LOCAL}s kill-after; a root step adds docker create ($C_CREATE + $K_LOCAL s) and the"
  echo "  removal it always waits for (up to $(gone_worst)s); a signal's stop of the running step: $(step_worst stop)s"
  for ph in pre stage vhost post rollback fast; do
    local v="STEPS_$ph" parts=""
    for e in ${!v}; do parts="$parts ${e%:*} ${e#*:}x$(step_worst "${e%:*}");"; done
    printf '  %-9s %5ss  %s\n' "$ph" "$(phase_worst "$ph")" "$parts"
  done
  echo "  margin    ${MARGIN}s (the act's own shell between steps)"
  echo "  NEED   = pre + stage + vhost + post + rollback + margin = $(budget_need)s: below it the act refuses in PRE"
  echo "  NEED_C = vhost + post + rollback + margin = $(budget_need_c)s: (c) VHOST starts only while this much is left"
  echo "  fast rollback (a signal within 20 s of the ceiling): worst $(phase_worst fast)s, best effort inside the"
  echo "  door's 15 s grace; NEED_C is what keeps the ceiling out of VHOST, POST and the rollback"
  echo "RULED_ACT_MAX_SECS=$(budget_ceiling)"
}

# ---------------------------------------------------------------------------------------------
STEP_PID=""; STEP_ARMED=0; STEP_CONTAINER=""; STEP_SEQ=0; BG_RC=0; BG_OUT=""
declare -A USED=()

bound_of() { [ -n "${BOUND[$1]:-}" ] || { echo "steps.sh: no bound for '$1'" >&2; echo 1; return; }; echo "${BOUND[$1]}"; }
count_step() { USED["$PHASE:$1"]=$(( ${USED["$PHASE:$1"]:-0} + 1 )); }

# run_bg <label> <stdin> <cmd...> -> BG_RC, BG_OUT (stdout and stderr). A real run keeps each
# step's output in $STEPDIR; a dry-run writes no file, so it runs the step in the foreground
# (a dry-run changes nothing, and a signal there only ends it).
run_bg() {
  local label="$1" inf="$2"; shift 2
  local secs; secs="$(bound_of "$label")"
  count_step "$label"
  if [ -z "${STEPDIR:-}" ]; then
    BG_OUT="$(timeout -k "$K_LOCAL" "$secs" "$@" < "$inf" 2>&1)"; BG_RC=$?
    return 0
  fi
  local n=$(( ${RUN_BG_SEQ:-0} + 1 )); RUN_BG_SEQ=$n
  local outf; outf="$STEPDIR/$(printf '%03d' "$n")-$label.out"
  STEP_ARMED=1
  timeout -k "$K_LOCAL" "$secs" "$@" < "$inf" > "$outf" 2>&1 &
  STEP_PID=$!
  wait "$STEP_PID"; BG_RC=$?
  STEP_PID=""; STEP_ARMED=0
  BG_OUT="$(cat "$outf" 2>/dev/null)"
  return 0
}

# container_gone <name>: 0 once docker lists no container by that name (after docker rm -f);
# 1 if that cannot be confirmed within C_GONE (a failing docker ps is not "gone")
container_gone() {
  local name="$1" t0 out rc
  t0=$(date +%s)
  while :; do
    timeout -k "$K_LOCAL" "$C_RM" docker rm -f "$name" >/dev/null 2>&1
    out="$(timeout -k 2 "$C_PS" docker ps -a --filter "name=^/${name}\$" --format '{{.Names}}' 2>&1)"; rc=$?
    if [ "$rc" -eq 0 ] && ! printf '%s\n' "$out" | grep -qxF -- "$name"; then return 0; fi
    [ $(( $(date +%s) - t0 )) -ge "$C_GONE" ] && return 1
    sleep 1
  done
}

pid_alive() { [ -e "/proc/$1" ] && [ "$(sed -n 's/^.*) \([A-Z]\).*$/\1/p' "/proc/$1/stat" 2>/dev/null)" != Z ]; }

# stop_step: the running step (if any) stopped - its process group TERM, KILL after STOP_GRACE -
# and, for a root step, its container removed and confirmed gone. STOP_PROBLEM says what failed.
stop_step() {
  STOP_PROBLEM=""
  local pid="${STEP_PID:-}"
  [ -z "$pid" ] && [ "${STEP_ARMED:-0}" = 1 ] && pid="$!"
  if [ -n "$pid" ] && pid_alive "$pid"; then
    say "   stopping the running step (process group $pid): TERM, then KILL after ${STOP_GRACE}s"
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null
    local i=0
    while [ "$i" -lt $(( STOP_GRACE * 10 )) ] && pid_alive "$pid"; do sleep 0.1; i=$((i + 1)); done
    kill -KILL -- "-$pid" 2>/dev/null; kill -KILL "$pid" 2>/dev/null
    wait "$pid" 2>/dev/null
    pid_alive "$pid" && STOP_PROBLEM="the step's process $pid did not end"
  fi
  STEP_PID=""; STEP_ARMED=0
  if [ -n "${STEP_CONTAINER:-}" ]; then
    if container_gone "$STEP_CONTAINER"; then say "   its container $STEP_CONTAINER is gone (docker ps -a lists no such name)"
    else STOP_PROBLEM="${STOP_PROBLEM:+$STOP_PROBLEM; }its container $STEP_CONTAINER could not be confirmed gone"; fi
    STEP_CONTAINER=""
  fi
  return 0
}

# root_route_exec <name> <bound label> <stdin> <script> <argv0> [args...] -> BG_RC, BG_OUT,
# ROUTE_GONE (1: confirmed gone; 0: not confirmed). The caller sets ROUTE_IMAGE, ROUTE_ARGS
# (array) and ROUTE_ENTRY (array).
root_route_exec() {
  local name="$1" label="$2" inf="$3" script="$4"; shift 4
  STEP_CONTAINER="$name"; ROUTE_GONE=0
  run_bg root-create /dev/null docker create --name "$name" --rm -i --pull=never --network none \
    "${ROUTE_ARGS[@]}" "$ROUTE_IMAGE" "${ROUTE_ENTRY[@]}" "$script" "$@"
  local crc=$BG_RC cout="$BG_OUT"
  if [ "$crc" -eq 0 ]; then
    run_bg "$label" "$inf" docker start -a -i "$name"
  else
    BG_RC=125; BG_OUT="[docker create failed, exit $crc: $(printf '%s' "$cout" | tail -n 3 | tr '\n' ' ')]"
  fi
  local rc=$BG_RC out="$BG_OUT"
  if container_gone "$name"; then ROUTE_GONE=1; fi
  STEP_CONTAINER=""
  BG_RC=$rc; BG_OUT="$out"
  return 0
}
