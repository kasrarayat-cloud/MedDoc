# stage-update.sh <new> <prev> <ts> - ROOT, the update act's (b) STAGE. Runs while quillfront serves
# /var/www/quillmd-front/current -> releases/<prev>, and touches neither current nor releases/<prev>:
#   1. guard: quillfront's file and link exist (an update of an installed page); current is the symlink
#      releases/<prev> (as PRE read it) and releases/<prev> a directory; <new> is not <prev>
#   2. releases/<new> (an earlier attempt's: never served, current is <prev>) and any releases/.staging-*
#      are moved aside, whole, into /var/www/quillmd-front/attic/<ts>-update/: renamed, never deleted
#   3. the site, from a tar on stdin, into releases/.staging-<new>-<ts>-<pid>/ (dirs 755, files 644,
#      root:root), renamed into place whole as releases/<new>
#   4. the listing the act verifies file by file; current read again: still releases/<prev>
set -u
new=${1:-}; prev=${2:-}; ts=${3:-}
for n in "$new" "$prev"; do
  case "$n" in ''|*[!0-9a-f]*) echo "STAGE-FAIL bad-name"; exit 3 ;; esac
  [ ${#n} -eq 12 ] || { echo "STAGE-FAIL bad-name-length"; exit 3; }
done
[ "$new" != "$prev" ] || { echo "STAGE-FAIL new-is-prev (releases/$new is already what current serves)"; exit 3; }
case "$ts" in [0-9]*T[0-9]*Z) ;; *) echo "STAGE-FAIL bad-ts"; exit 3 ;; esac
[ -L /etc/nginx/sites-enabled/quillfront ] && [ -f /etc/nginx/sites-available/quillfront ] \
  || { echo "STAGE-FAIL quillfront-not-installed (this is the update act: the first act installs the page)"; exit 3; }
base=/var/www/quillmd-front
rel=$base/releases
[ -d "$base" ] && [ ! -L "$base" ] && [ -d "$rel" ] && [ ! -L "$rel" ] || { echo "STAGE-FAIL no-releases-directory"; exit 3; }
was=$(readlink "$base/current" 2>/dev/null || echo none)
[ -L "$base/current" ] && [ "$was" = "releases/$prev" ] || { echo "STAGE-FAIL current-is-not-releases/$prev ($was): nothing moved"; exit 3; }
[ -d "$rel/$prev" ] && [ ! -L "$rel/$prev" ] || { echo "STAGE-FAIL no-previous-release releases/$prev"; exit 3; }
aside=""
for e in "$rel/$new" "$rel"/.staging-*; do
  [ -e "$e" ] || [ -L "$e" ] || continue
  if [ -z "$aside" ]; then
    aside="$base/attic/$ts-update"
    mkdir -p "$base/attic" && chown root:root "$base/attic" && chmod 755 "$base/attic" && mkdir -m 755 "$aside" \
      || { echo "STAGE-FAIL mkdir-aside $aside"; exit 3; }
  fi
  mv "$e" "$aside/" || { echo "STAGE-FAIL move-aside $e"; exit 3; }
  echo "MOVED-ASIDE releases/${e##*/} -> attic/$ts-update/${e##*/}"
done
[ -n "$aside" ] && echo "ASIDE $aside" || echo "ASIDE none (nothing from an earlier attempt)"
dest="$rel/$new"
tmp="$rel/.staging-$new-$ts-$$"
mkdir -m 700 "$tmp" || { echo "STAGE-FAIL mkdir-staging"; exit 3; }
echo "STAGING $tmp"
tar -xf - -C "$tmp" || { echo "STAGE-FAIL tar"; exit 3; }
bad=$(find "$tmp" ! -type f ! -type d | head -n 1)
[ -z "$bad" ] || { echo "STAGE-FAIL not-a-file-or-directory ${bad#"$tmp"/}"; exit 3; }
chown -R root:root "$tmp" && find "$tmp" -type d -exec chmod 755 {} + && find "$tmp" -type f -exec chmod 644 {} + \
  || { echo "STAGE-FAIL chown-chmod"; exit 3; }
mv -T "$tmp" "$dest" || { echo "STAGE-FAIL rename"; exit 3; }
echo "STAGED $dest"
echo "ROOT $(stat -c '%a %u %g' "$dest")"
qf_list_tree "$dest"
now=$(readlink "$base/current" 2>/dev/null || echo none)
[ "$now" = "releases/$prev" ] || { echo "STAGE-FAIL current-moved-during-the-stage ($now)"; exit 3; }
echo "CURRENT releases/$prev (unchanged: the swap is the next step)"
echo "STAGE-LISTED"
