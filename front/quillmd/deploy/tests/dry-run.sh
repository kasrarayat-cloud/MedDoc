#!/usr/bin/env bash
# dry-run.sh - `act.sh --dry-run` on THIS host (production mode, the live nginx), and the proof that
# it wrote nothing and ran no docker:
#   · a `docker` shim first on PATH records any call (there must be none)
#   · HOME is a scratch folder (the default receipts folder lives there: it must stay empty)
#   · before and after: the quillmd vhost's sha256 and stat, the listings of every directory under
#     /etc/nginx and of /var/www, that quillfront does not exist, and the nginx master and workers
#     (their start times included) - all equal
# The dry-run itself reads /etc/nginx's world-readable files and the times of every entry under it
# (stat: no content of anything else), /proc, and asks the hosts this nginx serves GET/HEAD
# questions. It never runs as root and never runs docker.
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
echo "── the dry-run on this host"
S="$(new_scratch dry-run)"
CO="$S/checkout"
make_checkout "$CO" || { no "make the test checkout"; summary dry-run; exit 1; }
mkdir -p "$S/shim" "$S/home"
cat > "$S/shim/docker" <<EOF
#!/bin/sh
echo "docker \$*" >> "$S/docker-calls.log"
exit 97
EOF
chmod +x "$S/shim/docker"
snap() {
  sha256sum /etc/nginx/sites-available/quillmd
  stat -c '%n %a %u %g %s %Y %i' /etc/nginx/sites-available/quillmd
  ls -la --time-style=+%s /etc/nginx /etc/nginx/sites-available /etc/nginx/sites-enabled /etc/nginx/snippets /etc/nginx/vhost-backups /etc/nginx/conf.d /var/www
  for p in /etc/nginx/sites-available/quillfront /etc/nginx/sites-enabled/quillfront /var/www/quillmd-front; do
    if [ -e "$p" ] || [ -L "$p" ]; then echo "$p EXISTS"; else echo "$p absent"; fi
  done
  local mp; mp="$(cat /run/nginx.pid)"; echo "master $mp"
  for d in /proc/[0-9]*; do [ "$(awk '{print $4}' "$d/stat" 2>/dev/null)" = "$mp" ] && echo "child ${d#/proc/} $(awk '{print $22}' "$d/stat")"; done | sort
}
snap > "$S/before.txt" 2>&1
(cd "$CO" && env -u ACT_MODE PATH="$S/shim:$PATH" HOME="$S/home" timeout 900 bash front/quillmd/deploy/act.sh --dry-run "$CO") > "$S/dry-run.log" 2>&1
RC=$?
snap > "$S/after.txt" 2>&1
sed 's/^/    /' "$S/dry-run.log" | grep -E '── |🔴|DRY-RUN END|\[dry-run\]|PRE:|oldest|margin|move from' | head -n 80
expect "the dry-run exits 0 on this host (every read-only PRE check passes)" test "$RC" -eq 0
expect "the dry-run ran no docker at all" test ! -s "$S/docker-calls.log"
expect "the dry-run wrote nothing under HOME (no receipts)" test -z "$(ls -A "$S/home")"
expect "the quillmd vhost, every directory under /etc/nginx, /var/www and the nginx processes are unchanged" cmp -s "$S/before.txt" "$S/after.txt"
expect "the dry-run printed every step through POST" grep -q '── post / etc' "$S/dry-run.log"
expect "the dry-run rendered quillfront from the live quillmd vhost, equal to the checkout's" grep -qF 'equals front/quillmd/deploy/nginx/quillfront byte for byte' "$S/dry-run.log"
expect "the dry-run read the routes: exactly the 4 move to quillfront, no default server moves" grep -q 'move from the quillmd vhost to quillfront; no default server moves' "$S/dry-run.log"
expect "the dry-run ran the freshness check on /etc/nginx (times only, as this user)" grep -q 'oldest of the master' "$S/dry-run.log"
echo "  the full log: $S/dry-run.log"
summary dry-run
