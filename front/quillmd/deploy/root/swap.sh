# swap.sh <sha12> - ROOT, (b) STAGE: /var/www/quillmd-front/current -> releases/<sha12>,
# atomically: a new symlink beside it, renamed over it (rename(2); mv -T so a
# symlink to a directory is replaced, never entered).
set -u
name=${1:-}
case "$name" in ''|*[!0-9a-f]*) echo "SWAP-FAIL bad-name"; exit 3 ;; esac
base=/var/www/quillmd-front
if [ ! -d "$base/releases/$name" ] || [ -L "$base/releases/$name" ]; then echo "SWAP-FAIL no-release $name"; exit 3; fi
cur="$base/current"
if [ -L "$cur" ]; then
  was=$(readlink "$cur"); echo "CURRENT-WAS $was"
  if [ "$was" = "releases/$name" ]; then echo "SWAP-OK current -> releases/$name (unchanged)"; exit 0; fi
elif [ -e "$cur" ]; then echo "SWAP-FAIL current-is-not-a-symlink"; exit 3
else echo "CURRENT-WAS (absent)"; fi
ts=$(date -u +%Y%m%dT%H%M%SZ)
tmp="$base/.current-$ts-$$"
ln -s "releases/$name" "$tmp" && mv -T "$tmp" "$cur" || { echo "SWAP-FAIL rename"; exit 3; }
now=$(readlink "$cur")
[ "$now" = "releases/$name" ] || { echo "SWAP-FAIL readback $now"; exit 3; }
echo "SWAP-OK current -> $now"
