# lib.sh - shared by every step in this folder; act.sh prepends it to the step.
# POSIX sh: the host's dash (docker create ... alpine:3 chroot /host /bin/sh -c) in
# production, busybox ash in the test containers. No bash-isms.

qf_sha() { sha256sum < "$1" | cut -d' ' -f1; }

# qf_list_tree <dir>: one line per entry below <dir>, sorted:
#   F <mode> <uid> <gid> <sha256> <path>   D <mode> <uid> <gid> - <path>
#   L - - - - <path> (a symlink)           X - - - - <path> (anything else)
qf_list_tree() {
  ( cd "$1" || exit 3
    find . -mindepth 1 | LC_ALL=C sort | while IFS= read -r p; do
      r=${p#./}
      if [ -L "$p" ]; then echo "L - - - - $r"
      elif [ -d "$p" ]; then echo "D $(stat -c '%a %u %g' "$p") - $r"
      elif [ -f "$p" ]; then echo "F $(stat -c '%a %u %g' "$p") $(sha256sum < "$p" | cut -d' ' -f1) $r"
      else echo "X - - - - $r"; fi
    done )
}

# qf_workers: the nginx master named by /run/nginx.pid and its children.
#   MASTER <pid>   WORKER <pid> running|shutting <starttime>   CHILD <pid> other
# <starttime> is field 22 of /proc/<pid>/stat: clock ticks after boot (the act turns it
# into a time with /proc/uptime, which is sub-second; /proc/stat's btime is whole seconds).
qf_workers() {
  if [ ! -r /run/nginx.pid ]; then echo "WORKERS-ERROR no-pidfile"; return 3; fi
  { read -r qf_mp < /run/nginx.pid; } 2>/dev/null || { echo "WORKERS-ERROR pidfile-unreadable"; return 3; }
  case "$qf_mp" in ''|*[!0-9]*) echo "WORKERS-ERROR bad-pidfile"; return 3 ;; esac
  if [ ! -r "/proc/$qf_mp/cmdline" ]; then echo "WORKERS-ERROR master-gone $qf_mp"; return 3; fi
  qf_mc=$(tr '\000' ' ' < "/proc/$qf_mp/cmdline")
  case "$qf_mc" in "nginx: master process"*) ;; *) echo "WORKERS-ERROR not-an-nginx-master $qf_mp"; return 3 ;; esac
  echo "MASTER $qf_mp"
  for qf_d in /proc/[0-9]*; do
    { read -r qf_st < "$qf_d/stat"; } 2>/dev/null || continue
    qf_rest=${qf_st##*) }
    set -f; set -- $qf_rest; set +f
    [ "${2:-}" = "$qf_mp" ] || continue
    qf_start=${20:-?}
    qf_c=$( { tr '\000' ' ' < "$qf_d/cmdline"; } 2>/dev/null )
    case "$qf_c" in
      *"is shutting down"*) echo "WORKER ${qf_d#/proc/} shutting $qf_start" ;;
      *"worker process"*) echo "WORKER ${qf_d#/proc/} running $qf_start" ;;
      *) echo "CHILD ${qf_d#/proc/} other" ;;
    esac
  done
}

# qf_stat <path>: "<t> <mode> <uid> <gid> <size> <mtime> <ctime>" of the name itself (a
# symlink is not followed); the times as stat's %y and %z, three words each, nanoseconds
# included (GNU and busybox stat print them alike).
qf_stat() {
  if [ -L "$1" ]; then qf_t=L; elif [ -d "$1" ]; then qf_t=D; elif [ -f "$1" ]; then qf_t=F; else qf_t=X; fi
  echo "$qf_t $(stat -c '%a %u %g %s %y %z' "$1")"
}
