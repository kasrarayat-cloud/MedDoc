#!/usr/bin/env bash
# dry-run.sh - the dry-runs on THIS host (production mode, the live nginx), and the proof that they wrote nothing and
# ran no docker:
#   · the FIRST act (act.sh) now that it has run (2026-11-29 10:23Z): it must REFUSE, quillfront being installed
#   · the UPDATE act (act-update.sh): exit 0, every read-only PRE check passing against the live page
# For each: a `docker` shim first on PATH records any call (there must be none); HOME is a scratch folder (the
# default receipts folder lives there: it must stay empty); before and after, the quillmd vhost's sha256 and stat,
# the listings of every directory under /etc/nginx, of /var/www and of /var/www/quillmd-front (and its releases),
# quillfront's two paths, and the nginx master and workers (their start times included) - all equal.
# The dry-runs read /etc/nginx's world-readable files and the times of every entry under it (stat: no content of
# anything else), the release directories (world-readable), /proc, and ask the hosts this nginx serves GET/HEAD
# questions. They never run as root and never run docker.
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
echo "── the dry-runs on this host"
S="$(new_scratch dry-run)"
CO="$S/checkout"; CO_U="$S/checkout-update"
make_checkout "$CO" || { no "make the first act's test checkout"; summary dry-run; exit 1; }
make_update_checkout "$CO_U" || { no "make the update act's test checkout"; summary dry-run; exit 1; }
mkdir -p "$S/shim" "$S/home" "$S/home-u"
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
  [ -f /etc/nginx/sites-available/quillfront ] && sha256sum /etc/nginx/sites-available/quillfront
  [ -L /etc/nginx/sites-enabled/quillfront ] && readlink /etc/nginx/sites-enabled/quillfront
  [ -d /var/www/quillmd-front ] && ls -la --time-style=+%s /var/www/quillmd-front /var/www/quillmd-front/releases /var/www/quillmd-front/attic
  local mp; mp="$(cat /run/nginx.pid)"; echo "master $mp"
  for d in /proc/[0-9]*; do [ "$(awk '{print $4}' "$d/stat" 2>/dev/null)" = "$mp" ] && echo "child ${d#/proc/} $(awk '{print $22}' "$d/stat")"; done | sort
}

echo "  · the first act (act.sh): it has run, so it must refuse"
snap > "$S/before.txt" 2>&1
(cd "$CO" && env -u ACT_MODE PATH="$S/shim:$PATH" HOME="$S/home" timeout 900 bash front/quillmd/deploy/act.sh --dry-run "$CO") > "$S/dry-run.log" 2>&1
RC=$?
snap > "$S/after.txt" 2>&1
sed 's/^/    /' "$S/dry-run.log" | grep -E '🔴|DRY-RUN END' | head -n 12
expect "first act: the dry-run refuses on this host (exit 1)" test "$RC" -eq 1
expect "first act: it refuses because quillfront is installed (its file already exists)" grep -q 'sites-available/quillfront already exists' "$S/dry-run.log"
expect "first act: the dry-run ran no docker at all" test ! -s "$S/docker-calls.log"
expect "first act: the dry-run wrote nothing under HOME (no receipts)" test -z "$(ls -A "$S/home")"
expect "first act: the quillmd vhost, every directory under /etc/nginx, /var/www and the nginx processes are unchanged" cmp -s "$S/before.txt" "$S/after.txt"

echo "  · the update act (act-update.sh)"
snap > "$S/before-u.txt" 2>&1
(cd "$CO_U" && env -u ACT_MODE PATH="$S/shim:$PATH" HOME="$S/home-u" timeout 900 bash front/quillmd/deploy/act-update.sh --dry-run "$CO_U") > "$S/dry-run-u.log" 2>&1
RC=$?
snap > "$S/after-u.txt" 2>&1
NEW="$(release_of "$CO_U")"
sed 's/^/    /' "$S/dry-run-u.log" | grep -E '── |🔴|DRY-RUN END|UPDATE-PRE:|current ->|the new release|a complete release|declared previous release' | head -n 60
expect "update act: the dry-run exits 0 on this host (every read-only PRE check passes)" test "$RC" -eq 0
expect "update act: the dry-run ran no docker at all" test ! -s "$S/docker-calls.log"
expect "update act: the dry-run wrote nothing under HOME (no receipts)" test -z "$(ls -A "$S/home-u")"
expect "update act: the quillmd vhost, /etc/nginx, quillfront, /var/www/quillmd-front and the nginx processes are unchanged" cmp -s "$S/before-u.txt" "$S/after-u.txt"
expect "update act: it named the new release releases/$NEW, not current on this host" \
  bash -c "grep -q 'the new release: /var/www/quillmd-front/releases/$NEW' '$S/dry-run-u.log' && ! grep -q 'is already current' '$S/dry-run-u.log'"
expect "update act: the installed quillfront is the checkout's, byte for byte (the CSP did not move)" \
  bash -c "grep -q 'QF-FILE present 644 0 0 [0-9]* $(fsha "$CO_U/front/quillmd/deploy/nginx/quillfront")' '$S/dry-run-u.log'"
expect "update act: the previous release (what current serves) is complete and root-owned" grep -q 'a complete release: ' "$S/dry-run-u.log"
expect "update act: current serves the release the declaration names (its name and site-tree: the Baseline's line)" \
  grep -q 'is the declared previous release (site-tree [0-9a-f]\{64\})' "$S/dry-run-u.log"
expect "update act: the live hosts serve the previous release as declared (UPDATE-PRE)" grep -q 'UPDATE-PRE: [0-9]* of [0-9]* checks pass' "$S/dry-run-u.log"
expect "update act: the dry-run printed every step through POST" grep -q '── post / etc' "$S/dry-run-u.log"
echo "  the full logs: $S/dry-run.log $S/dry-run-u.log"
summary dry-run
