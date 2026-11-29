# install.sh <quillmd-vhost-sha> <quillfront-sha> <ts> - ROOT, (c) VHOST.
# stdin: a tar holding the one file "quillfront".
#   1. guard: the quillmd vhost is the declared state (QUILLMD_VHOST_AFTER, never written by this
#      act), and neither /etc/nginx/sites-available/quillfront nor sites-enabled/quillfront exists
#   2. the file arrives in /var/www/quillmd-front/attic/.incoming-<ts>-<pid>/ (outside /etc/nginx,
#      so nothing but the act's own two paths ever appears there), is checked, 644 root:root
#   3. it is moved to /etc/nginx/sites-available/quillfront and read back
#   4. the link /etc/nginx/sites-enabled/quillfront -> /etc/nginx/sites-available/quillfront is
#      made (symlink(2): one step; nginx reads the file only through it) and read back
# Markers the act reads: NGINX-UNTOUCHED (a refusal before step 3: nothing under /etc/nginx
# written), QF-FILE-WRITTEN, QF-LINK-WRITTEN, INSTALL-OK.
set -u
qm_sha=${1:-}; qf_sha=${2:-}; ts=${3:-}
V=/etc/nginx/sites-available/quillmd
F=/etc/nginx/sites-available/quillfront
L=/etc/nginx/sites-enabled/quillfront
T=/etc/nginx/sites-available/quillfront
untouched() { echo "INSTALL-FAIL $* (NGINX-UNTOUCHED)"; exit 3; }
fail() { echo "INSTALL-FAIL $*"; exit 3; }
for x in "$qm_sha" "$qf_sha"; do
  case "$x" in *[!0-9a-f]*|'') untouched "bad-sha-argument" ;; esac
  [ ${#x} -eq 64 ] || untouched "bad-sha-argument"
done
case "$ts" in [0-9]*T[0-9]*Z) ;; *) untouched "bad-ts" ;; esac
[ -f "$V" ] && [ ! -L "$V" ] || untouched "quillmd-vhost-not-a-regular-file"
cur=$(qf_sha "$V")
[ "$cur" = "$qm_sha" ] || untouched "quillmd-vhost-changed $cur"
if [ -e "$F" ] || [ -L "$F" ]; then untouched "quillfront-file-exists"; fi
if [ -e "$L" ] || [ -L "$L" ]; then untouched "quillfront-link-exists"; fi
[ -d /etc/nginx/sites-available ] && [ -d /etc/nginx/sites-enabled ] || untouched "no-sites-directories"
inc="/var/www/quillmd-front/attic/.incoming-$ts-$$"
mkdir -p /var/www/quillmd-front/attic && mkdir -m 700 "$inc" || untouched "incoming-mkdir"
tar -xf - -C "$inc" || untouched "incoming-tar"
[ -f "$inc/quillfront" ] && [ ! -L "$inc/quillfront" ] || untouched "incoming-not-a-file"
[ "$(qf_sha "$inc/quillfront")" = "$qf_sha" ] || untouched "incoming-sha"
chown root:root "$inc/quillfront" && chmod 644 "$inc/quillfront" || untouched "incoming-chown-chmod"
# the guards once more, right before the move
[ "$(qf_sha "$V")" = "$qm_sha" ] || untouched "quillmd-vhost-changed-late"
if [ -e "$F" ] || [ -L "$F" ] || [ -e "$L" ] || [ -L "$L" ]; then untouched "quillfront-appeared-late"; fi
mv -T "$inc/quillfront" "$F" || { if [ -e "$F" ] || [ -L "$F" ]; then fail "file-move"; else untouched "file-move"; fi; }
echo "QF-FILE-WRITTEN $F"
[ -f "$F" ] && [ ! -L "$F" ] && [ "$(stat -c '%a %u %g' "$F")" = "644 0 0" ] && [ "$(qf_sha "$F")" = "$qf_sha" ] \
  || fail "file-readback"
ln -s "$T" "$L" || fail "link"
echo "QF-LINK-WRITTEN $L -> $T"
[ -L "$L" ] && [ "$(readlink "$L")" = "$T" ] || fail "link-readback"
rmdir "$inc" 2>/dev/null || true
[ "$(qf_sha "$V")" = "$qm_sha" ] || fail "quillmd-vhost-readback"
echo "QF-FILE $(stat -c '%a %u %g %s' "$F") QF-LINK $(readlink "$L")"
echo "INSTALL-OK"
