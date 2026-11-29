# reload.sh [<wait-secs>] - ROOT: SIGHUP to the nginx master named by
# /run/nginx.pid, then CONFIRM the reload applied: within <wait-secs> (30) the
# master (same pid) runs as many workers as before and none of them is one of the
# old running ones. Old workers may linger as "is shutting down" while they
# finish open connections: allowed. A reload nginx rejected keeps the old
# workers running, and is reported.
set -u
max=${1:-30}
case "$max" in ''|*[!0-9]*) max=30 ;; esac
before=$(qf_workers) || { printf '%s\n' "$before"; echo "RELOAD-FAIL cannot-read-workers"; exit 3; }
mp=$(printf '%s\n' "$before" | sed -n 's/^MASTER //p')
old=$(printf '%s\n' "$before" | sed -n 's/^WORKER \([0-9]*\) running .*$/\1/p' | sort)
n_old=$(printf '%s\n' "$old" | grep -c .)
[ "$n_old" -gt 0 ] || { echo "RELOAD-FAIL no-running-workers"; exit 3; }
echo "BEFORE master=$mp running-workers=$n_old"
kill -HUP "$mp" || { echo "RELOAD-FAIL kill-HUP"; exit 3; }
i=0; n_new=0; common=$n_old
while [ "$i" -lt "$max" ]; do
  sleep 1; i=$((i + 1))
  now=$(qf_workers) || continue
  mp2=$(printf '%s\n' "$now" | sed -n 's/^MASTER //p')
  [ "$mp2" = "$mp" ] || { echo "RELOAD-FAIL master-changed $mp -> $mp2"; exit 3; }
  run=$(printf '%s\n' "$now" | sed -n 's/^WORKER \([0-9]*\) running .*$/\1/p' | sort)
  n_new=$(printf '%s\n' "$run" | grep -c .)
  common=$(printf '%s\n%s\n' "$old" "$run" | grep . | sort | uniq -d | grep -c .)
  if [ "$n_new" -eq "$n_old" ] && [ "$common" -eq 0 ]; then
    shutting=$(printf '%s\n' "$now" | grep -c ' shutting$')
    echo "RELOAD-CONFIRMED master=$mp running-before=$n_old running-now=$n_new old-still-running=0 old-shutting-down=$shutting after=${i}s"
    exit 0
  fi
done
echo "RELOAD-NOT-CONFIRMED master=$mp running-before=$n_old running-now=$n_new old-still-running=$common after=${i}s"
exit 4
