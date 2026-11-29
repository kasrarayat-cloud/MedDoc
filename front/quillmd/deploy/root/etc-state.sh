# etc-state.sh <sha|nosha> - READ-ONLY. What PRE, POST and the rollback compare, and what the
# freshness check reads:
#   E <t> <mode> <uid> <gid> <size> <sha256|-|unreadable> <mtime> <ctime> <path>
#       every entry under /etc/nginx, /etc/nginx itself included (E-LINK <path> -> <target>
#       follows each symlink's line)
#   N <kind> <path>        every file the loaded configuration names (nginx -T): each
#                          configuration file ("conf") and each ssl_* file
#   S L|l <t> <size> <mtime> <ctime> <path>
#                          that file followed (L) and the name itself (l): times and size only;
#                          no certificate or key is read
# "sha" is the root step (PRE, before the reload, POST, the rollback): every regular file's
# sha256 and the N/S lines. "nosha" is the dry-run, run as the invoking user: the E lines with
# times only, no file content read, no nginx -T.
mode=${1:-sha}
case "$mode" in sha|nosha) ;; *) echo "ETC-STATE-FAIL bad-mode"; exit 3 ;; esac
echo "ETC-STATE v1 $mode"
find /etc/nginx 2>/dev/null | LC_ALL=C sort | while IFS= read -r p; do
  if [ -d "$p" ] && [ ! -L "$p" ] && { [ ! -r "$p" ] || [ ! -x "$p" ]; }; then echo "E-UNREADABLE-DIR $p"; fi
  line=$(qf_stat "$p" 2>/dev/null) || { echo "E-UNREADABLE $p"; continue; }
  sha=-
  if [ "$mode" = sha ] && [ -f "$p" ] && [ ! -L "$p" ]; then
    sha=$(sha256sum < "$p" 2>/dev/null | cut -d' ' -f1); [ -n "$sha" ] || sha=unreadable
  fi
  set -f; set -- $line; set +f
  echo "E $1 $2 $3 $4 $5 $sha $6 $7 $8 $9 ${10} ${11} $p"
  [ "$1" = L ] && echo "E-LINK $p -> $(readlink "$p")"
done
if [ "$mode" = sha ]; then
  /usr/sbin/nginx -T >/dev/null 2>&1; echo "NGINX-T-DUMP-RC=$?"
  /usr/sbin/nginx -T 2>/dev/null | sed -n -E \
      -e 's/^# configuration file (.*):$/conf \1/p' \
      -e 's/^[[:space:]]*(ssl_certificate|ssl_certificate_key|ssl_dhparam|ssl_trusted_certificate|ssl_client_certificate|ssl_crl|ssl_password_file|ssl_stapling_file|ssl_session_ticket_key)[[:space:]]+([^;[:space:]]+).*$/\1 \2/p' \
    | tr -d "\"'" | LC_ALL=C sort -u | while read -r kind p; do
    echo "N $kind $p"
    case "$p" in *'$'*) continue ;; esac
    if [ ! -e "$p" ] && [ ! -L "$p" ]; then echo "S-MISSING $p"; continue; fi
    if [ -d "$p" ]; then t=D; elif [ -f "$p" ]; then t=F; else t=X; fi
    echo "S L $t $(stat -L -c '%s %y %z' "$p") $p"
    if [ -L "$p" ]; then t=L; fi
    echo "S l $t $(stat -c '%s %y %z' "$p") $p"
  done
fi
echo "ETC-STATE-DONE"
