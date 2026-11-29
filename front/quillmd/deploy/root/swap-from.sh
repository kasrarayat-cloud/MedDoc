# swap-from.sh <from> <to> - ROOT, the update act's (c) SWAP and its rollback: /var/www/quillmd-front/current
# from releases/<from> to releases/<to>, atomically (a new symlink beside it, renamed over it: rename(2);
# mv -T so a symlink to a directory is replaced, never entered), and only from those two states:
#   current -> releases/<to> already   SWAP-OK ... (unchanged): nothing written
#   current -> releases/<from>         the swap, read back
#   anything else                      SWAP-FAIL ...: NOT touched (somebody else's state)
# releases/<from> is never touched: a swap back is this script with its two names exchanged.
set -u
from=${1:-}; to=${2:-}
for n in "$from" "$to"; do
  case "$n" in ''|*[!0-9a-f]*) echo "SWAP-FAIL bad-name"; exit 3 ;; esac
  [ ${#n} -eq 12 ] || { echo "SWAP-FAIL bad-name-length"; exit 3; }
done
base=/var/www/quillmd-front
cur="$base/current"
if [ ! -d "$base/releases/$to" ] || [ -L "$base/releases/$to" ]; then echo "SWAP-FAIL no-release releases/$to: NOT touched"; exit 3; fi
if [ ! -L "$cur" ]; then echo "SWAP-FAIL current-is-not-a-symlink: NOT touched"; exit 3; fi
was=$(readlink "$cur")
echo "CURRENT-WAS $was"
if [ "$was" = "releases/$to" ]; then echo "SWAP-OK current -> releases/$to (unchanged)"; exit 0; fi
[ "$was" = "releases/$from" ] || { echo "SWAP-FAIL current-in-a-third-state $was (neither releases/$from nor releases/$to): NOT touched"; exit 3; }
ts=$(date -u +%Y%m%dT%H%M%SZ)
tmp="$base/.current-$ts-$$"
ln -s "releases/$to" "$tmp" && mv -T "$tmp" "$cur" || { echo "SWAP-FAIL rename"; exit 3; }
now=$(readlink "$cur")
[ "$now" = "releases/$to" ] || { echo "SWAP-FAIL readback $now"; exit 3; }
echo "SWAP-OK current -> $now (was $was)"
