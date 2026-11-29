#!/usr/bin/env bash
# signals.sh - F-2: the act stopped in the middle of a step, against throwaway hosts.
#   ceiling-probe  THE DOOR'S OWN CEILING: the act through scripts/run-ruled-mutation.sh with
#                  RULED_ACT_MAX_SECS=60, so run_watched's `timeout -k 15 60` sends TERM at 60 s and
#                  KILL 15 s later, while the POST probe (a local step) runs. The act must stop that
#                  step's process group, roll back (fast: within 20 s of the ceiling), and print its
#                  RESULT line and the door's sentinel inside the 15 s - and leave no part of the step
#   ceiling-root   the same, while a root step (the POST listing of /etc/nginx) runs: its container
#                  is removed and confirmed gone before the rollback starts
#   operator-term  a TERM from somebody (not the ceiling) during the POST probe: the full rollback,
#                  HTTP checks included
#   rollback-term  TERM, HUP and INT sent to the act WHILE it rolls back (a fault after the reload,
#                  the restore step slowed to 20 s): ignored; the rollback runs to its end (exit 4,
#                  quillfront moved aside, reloaded, the old site back), no MANUAL ACTION
# ACT_TEST_IGNORE_BUDGET lets the act start under a 60 s ceiling (it refuses one below its budget);
# ACT_TEST_PROBE_DELAY_POST and ACT_TEST_SLOW_STEP make the chosen step outlast the ceiling.
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
echo "── signals: the act stopped mid-step (F-2), against throwaway hosts ($NGINX_IMAGE)"
command -v docker >/dev/null && command -v curl >/dev/null && command -v openssl >/dev/null || { no "docker, curl and openssl are needed"; exit 1; }
RUN="$(new_scratch signals)"
CO="$RUN/checkout"
make_checkout "$CO" || { no "make the test checkout"; summary signals; exit 1; }
CONTAINERS=()
cleanup() { local c; for c in "${CONTAINERS[@]}"; do stop_host "$c"; done; }
trap cleanup EXIT
mkdir -p "$RUN/certs" && make_certs "$RUN/certs" || { no "test certificates"; exit 1; }
fresh() { C="qf-sig-$1-$$"; S="$RUN/$1"; mkdir -p "$S"; cp -a "$RUN/certs" "$S/certs"; start_host "$C" "$S" || { no "start the test host for $1"; return 1; }; CONTAINERS+=("$C"); }
qf_state() { in_host "$1" 'test -e /etc/nginx/sites-available/quillfront && echo file; test -L /etc/nginx/sites-enabled/quillfront && echo link; true' | tr '\n' ' '; }
log_has() { grep -q -- "$2" "$1"; }
secs_of() { local t; t="$(grep -m1 -- "$2" "$1" | sed -n 's/^\([0-9][0-9]\):\([0-9][0-9]\):\([0-9][0-9]\)Z .*/\1 \2 \3/p')"; [ -n "$t" ] || { echo -1; return; }; set -- $t; echo $(( 10#$1 * 3600 + 10#$2 * 60 + 10#$3 )); }
act_pid_of() { sed -n 's/^.*receipts: .*\/[0-9]*T[0-9]*Z-\([0-9]*\)$/\1/p' "$1" | head -n 1; }
no_step_containers() { [ -n "$1" ] && [ -z "$(docker ps -a --format '{{.Names}}' | grep -E -- "^qf-act-[0-9t]+z-$1-" || true)" ]; }
no_process_of() {  # no process still runs with this checkout's helper on its command line (read from /proc)
  local d c
  for d in /proc/[0-9]*; do
    c="$( { tr '\000' ' ' < "$d/cmdline"; } 2>/dev/null)" || continue   # a process may end while it is read
    case "$c" in *"$CO/front/quillmd/deploy/frontdeploy.py"*) echo "      still running: ${d#/proc/} ${c:0:120}"; return 1 ;; esac
  done
  return 0
}
judge_ceiling() {  # judge_ceiling <tag> <log> <the step's name in the act's log>
  local tag="$1" log="$2" what="$3" t_sig t_res
  expect "$tag: the door's ceiling fired (run_watched's timeout -k 15 60)" log_has "$log" 'WALL-CLOCK CEILING 60s REACHED'
  expect "$tag: the act took the signal during $what" log_has "$log" "signal TERM during $what"
  expect "$tag: it stopped the running step's process group" log_has "$log" 'stopping the running step (process group'
  expect "$tag: within 20 s of the ceiling it chose the fast rollback" log_has "$log" 'the fast rollback (no HTTP checks)'
  expect "$tag: ROLLBACK ran" log_has "$log" 'ROLLBACK, because: signal TERM'
  expect "$tag: the RESULT line: exit 4, rolled back" log_has "$log" 'RESULT: exit 4: FAILED after the vhost step began; ROLLED BACK'
  expect "$tag: the door's sentinel was printed" log_has "$log" '__RULED_ACT_COMPLETE__'
  t_sig="$(secs_of "$log" "signal TERM during")"; t_res="$(secs_of "$log" "RESULT: exit 4")"
  expect "$tag: RESULT came $(( t_res - t_sig ))s after the signal, inside the door's 15 s grace" test "$t_sig" -ge 0 -a "$t_res" -ge "$t_sig" -a $(( t_res - t_sig )) -lt 15
  expect "$tag: quillfront's file and link are gone from /etc/nginx" test -z "$(qf_state "$C" | tr -d ' ')"
  expect "$tag: /etc/nginx is exactly as before the act" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
  curl_host "$C" quillmd.com / -D "$S/h-root.txt" -o /dev/null
  expect "$tag: https://quillmd.com/ is the old site again (via Caddy)" grep -qi '^via: 1.1 Caddy' "$S/h-root.txt"
  expect "$tag: no step container of this act is left" no_step_containers "$(act_pid_of "$log")"
  expect "$tag: no process of the stopped step is left" no_process_of
}

echo "  · ceiling-probe: the door's ceiling during the POST probe"
fresh ceiling-probe || exit 1
etc_listing "$C" > "$S/etc-before.txt"
QF_MAX_SECS=60 run_act "$C" "$CO" "$S" "$S/act.log" ACT_TEST_IGNORE_BUDGET=1 ACT_TEST_PROBE_DELAY_POST=600
sed -n '/signal TERM/,$p' "$S/act.log" | grep -vE '^\s+\|' | sed 's/^/      /' | head -n 30
judge_ceiling ceiling-probe "$S/act.log" "post / http"

echo "  · ceiling-root: the door's ceiling during a root step (the POST listing)"
fresh ceiling-root || exit 1
etc_listing "$C" > "$S/etc-before.txt"
QF_MAX_SECS=60 run_act "$C" "$CO" "$S" "$S/act.log" ACT_TEST_IGNORE_BUDGET=1 ACT_TEST_SLOW_STEP=etc-post ACT_TEST_SLOW_SECS=600
sed -n '/signal TERM/,$p' "$S/act.log" | grep -vE '^\s+\|' | sed 's/^/      /' | head -n 30
judge_ceiling ceiling-root "$S/act.log" "post / etc"
expect "ceiling-root: the slow step's container was confirmed gone before the rollback" \
  log_has "$S/act.log" 'its container qf-act-.*-etc-post is gone (docker ps -a lists no such name)'

echo "  · operator-term: a TERM from somebody, far from the ceiling, during the POST probe"
fresh operator-term || exit 1
etc_listing "$C" > "$S/etc-before.txt"
P80="$(docker port "$C" 80/tcp | head -n 1 | sed 's/.*://')"; P443="$(docker port "$C" 443/tcp | head -n 1 | sed 's/.*://')"
DECL_COMMIT="$(git -C "$CO" log -1 --format=%H -- "$DECL_REL")"
( cd "$CO" && exec env ACT_MODE=test ACT_TEST_CONTAINER="$C" ACT_TEST_ADDR=127.0.0.1 ACT_TEST_PORTMAP="80=$P80,443=$P443" \
    ACT_TEST_CAFILE="$S/certs/ca.pem" ACT_TEST_CONF_DIR="$S/seed/sites" ACT_TEST_CONFD_DIR="$S/conf.d" ACT_RECEIPTS_DIR="$S/receipts" \
    RULED_ACT_MAX_SECS="$(budget_secs)" RULED_MUTATION_DECLARATION="$DECL_REL" RULED_MUTATION_DECL_COMMIT="$DECL_COMMIT" \
    ACT_TEST_PROBE_DELAY_POST=600 bash front/quillmd/deploy/act.sh "$CO" ) > "$S/act.log" 2>&1 &
APID=$!
for i in $(seq 1 120); do grep -q '── post / http' "$S/act.log" && break; sleep 1; done
sleep 3   # the probe step is running now (its own output reaches the log only when it ends)
kill -TERM "$APID"
for i in $(seq 1 240); do kill -0 "$APID" 2>/dev/null || break; sleep 1; done
wait "$APID"; ARC=$?
sed -n '/signal TERM/,$p' "$S/act.log" | grep -vE '^\s+\||🟢 (co-tenant|http)' | sed 's/^/      /' | head -n 30
expect "operator-term: the act exited 4" test "$ARC" -eq 4
expect "operator-term: it took the signal during post / http" log_has "$S/act.log" 'signal TERM during post / http'
expect "operator-term: far from the ceiling: the full rollback, not the fast one" not log_has "$S/act.log" 'the fast rollback'
expect "operator-term: the rollback's HTTP checks passed" log_has "$S/act.log" 'ROLLBACK: [0-9]* of [0-9]* checks pass'
expect "operator-term: /etc/nginx is exactly as before the act" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
expect "operator-term: no process of the stopped step is left" no_process_of
expect "operator-term: every step was inside the budget table" not log_has "$S/act.log" 'BUDGET TABLE OUT OF DATE'

echo "  · rollback-term: TERM, HUP and INT to the act while it rolls back"
fresh rollback-term || exit 1
etc_listing "$C" > "$S/etc-before.txt"
P80="$(docker port "$C" 80/tcp | head -n 1 | sed 's/.*://')"; P443="$(docker port "$C" 443/tcp | head -n 1 | sed 's/.*://')"
DECL_COMMIT="$(git -C "$CO" log -1 --format=%H -- "$DECL_REL")"
( cd "$CO" && exec env ACT_MODE=test ACT_TEST_CONTAINER="$C" ACT_TEST_ADDR=127.0.0.1 ACT_TEST_PORTMAP="80=$P80,443=$P443" \
    ACT_TEST_CAFILE="$S/certs/ca.pem" ACT_TEST_CONF_DIR="$S/seed/sites" ACT_TEST_CONFD_DIR="$S/conf.d" ACT_RECEIPTS_DIR="$S/receipts" \
    RULED_ACT_MAX_SECS="$(budget_secs)" RULED_MUTATION_DECLARATION="$DECL_REL" RULED_MUTATION_DECL_COMMIT="$DECL_COMMIT" \
    ACT_TEST_FAULT=reload ACT_TEST_SLOW_STEP=restore ACT_TEST_SLOW_SECS=20 bash front/quillmd/deploy/act.sh "$CO" ) > "$S/act.log" 2>&1 &
APID=$!
for i in $(seq 1 240); do grep -q '── rollback / restore' "$S/act.log" && break; sleep 1; done
sleep 4   # the restore step (a root step, slowed to 20 s) is running now
T_SENT="$(date -u +%H:%M:%S)"
kill -TERM "$APID"; sleep 1; kill -HUP "$APID"; sleep 1; kill -INT "$APID"; sleep 2
ALIVE=no; kill -0 "$APID" 2>/dev/null && ALIVE=yes
for i in $(seq 1 240); do kill -0 "$APID" 2>/dev/null || break; sleep 1; done
wait "$APID"; ARC=$?
sed -n '/ROLLBACK, because/,$p' "$S/act.log" | grep -vE '^\s+\||🟢 (co-tenant|http)' | sed 's/^/      /' | head -n 30
t_of() { local t; t="$(printf '%s' "$1" | sed -n 's/^\([0-9][0-9]\):\([0-9][0-9]\):\([0-9][0-9]\).*/\1 \2 \3/p')"; set -- $t; echo $(( 10#$1 * 3600 + 10#$2 * 60 + 10#$3 )); }
T_S="$(t_of "$T_SENT")"; T_R="$(secs_of "$S/act.log" '── rollback / restore')"; T_N="$(secs_of "$S/act.log" '── rollback / nginx-t')"
expect "rollback-term: the three signals were sent while the restore step ran (restore at ${T_R}s, signals at ${T_S}s, nginx -t at ${T_N}s)" \
  test "$T_R" -ge 0 -a "$T_S" -ge "$T_R" -a "$T_N" -gt "$((T_S + 3))"
expect "rollback-term: the act was still running 2 s after them (ignored, not handled)" test "$ALIVE" = yes
expect "rollback-term: the act said it ignores them from the rollback's start" log_has "$S/act.log" 'TERM, INT and HUP are ignored from here until the rollback ends'
expect "rollback-term: the act exited 4 (ROLLED BACK)" test "$ARC" -eq 4
expect "rollback-term: the rollback ran to its end: its HTTP checks passed" log_has "$S/act.log" 'ROLLBACK: [0-9]* of [0-9]* checks pass'
expect "rollback-term: no MANUAL ACTION" not log_has "$S/act.log" 'MANUAL ACTION'
expect "rollback-term: no signal was handled during the rollback" not log_has "$S/act.log" 'signal [A-Z]* during'
expect "rollback-term: the rollback's reload was confirmed" test "$(grep -c 'RELOAD-CONFIRMED' "$S/act.log")" -ge 2
expect "rollback-term: quillfront's file and link are gone from /etc/nginx" test -z "$(qf_state "$C" | tr -d ' ')"
expect "rollback-term: /etc/nginx is exactly as before the act" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
curl_host "$C" quillmd.com / -D "$S/h-root.txt" -o /dev/null
expect "rollback-term: https://quillmd.com/ is the old site again (via Caddy)" grep -qi '^via: 1.1 Caddy' "$S/h-root.txt"
expect "rollback-term: no step container of this act is left" no_step_containers "$(act_pid_of "$S/act.log")"
expect "rollback-term: no process of the act is left" no_process_of
summary signals
