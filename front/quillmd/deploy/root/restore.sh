# restore.sh <quillfront-sha> <ts> - ROOT, (e) ROLLBACK. Takes quillfront out of nginx's
# configuration by moving its two paths aside (renamed, never deleted) into
# /var/www/quillmd-front/attic/<ts>-rollback/, outside /etc/nginx:
#   the link first (nginx reads the file only through it), moved only if it is ours (a symlink
#     to /etc/nginx/sites-available/quillfront); anything else there is REFUSED, not touched
#   then the file, moved only if its bytes are ours; anything else there is REFUSED, not touched
# Either already absent is fine (a step killed before it made them). Nothing else under
# /etc/nginx is touched: the quillmd vhost was never written.
set -u
qf_sha=${1:-}; ts=${2:-}
F=/etc/nginx/sites-available/quillfront
L=/etc/nginx/sites-enabled/quillfront
T=/etc/nginx/sites-available/quillfront
fail() { echo "RESTORE-FAIL $*"; exit 3; }
case "$qf_sha" in *[!0-9a-f]*|'') fail "bad-sha-argument" ;; esac
[ ${#qf_sha} -eq 64 ] || fail "bad-sha-argument"
case "$ts" in [0-9]*T[0-9]*Z) ;; *) fail "bad-ts" ;; esac
aside="/var/www/quillmd-front/attic/$ts-rollback"
mk() { [ -d "$aside" ] || { mkdir -p /var/www/quillmd-front/attic && mkdir -m 700 "$aside"; } || fail "mkdir-aside $aside"; }
if [ -L "$L" ]; then
  t=$(readlink "$L")
  [ "$t" = "$T" ] || fail "link-in-a-third-state -> $t: NOT touched"
  mk; mv "$L" "$aside/sites-enabled-quillfront" || fail "link-move"
  echo "LINK-MOVED-ASIDE $L -> $aside/sites-enabled-quillfront"
elif [ -e "$L" ]; then
  fail "link-in-a-third-state (not a symlink): NOT touched"
else
  echo "LINK-ALREADY-ABSENT"
fi
if [ -L "$F" ]; then
  fail "file-in-a-third-state (a symlink): NOT touched"
elif [ -f "$F" ]; then
  s=$(qf_sha "$F")
  [ "$s" = "$qf_sha" ] || fail "file-in-a-third-state $s: NOT touched"
  mk; mv "$F" "$aside/sites-available-quillfront" || fail "file-move"
  echo "FILE-MOVED-ASIDE $F -> $aside/sites-available-quillfront"
elif [ -e "$F" ]; then
  fail "file-in-a-third-state (not a regular file): NOT touched"
else
  echo "FILE-ALREADY-ABSENT"
fi
if [ -e "$L" ] || [ -L "$L" ] || [ -e "$F" ] || [ -L "$F" ]; then fail "still-present"; fi
echo "RESTORE-OK"
