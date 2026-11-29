# stage.sh <sha12> <ts> - ROOT, (b) STAGE. Runs only while nothing serves /var/www/quillmd-front
# (no quillfront file or link under /etc/nginx: checked here again, right before anything moves).
#   1. whatever an earlier attempt left in /var/www/quillmd-front (releases/, current, temporary
#      .current-* links) is moved aside, whole, into /var/www/quillmd-front/attic/<ts>-stage/:
#      renamed, never deleted (PRE has already refused anything that is not an earlier attempt's)
#   2. the site, from a tar on stdin, into releases/<sha12>/ (dirs 755, files 644, root:root):
#      extracted into a private staging directory first and renamed into place whole
# Prints the listing the act verifies file by file.
set -u
name=${1:-}; ts=${2:-}
case "$name" in ''|*[!0-9a-f]*) echo "STAGE-FAIL bad-name"; exit 3 ;; esac
[ ${#name} -eq 12 ] || { echo "STAGE-FAIL bad-name-length"; exit 3; }
case "$ts" in [0-9]*T[0-9]*Z) ;; *) echo "STAGE-FAIL bad-ts"; exit 3 ;; esac
for p in /etc/nginx/sites-available/quillfront /etc/nginx/sites-enabled/quillfront; do
  if [ -e "$p" ] || [ -L "$p" ]; then echo "STAGE-FAIL quillfront-exists $p (/var/www/quillmd-front may be served: nothing moved)"; exit 3; fi
done
base=/var/www/quillmd-front
if [ -L "$base" ] || { [ -e "$base" ] && [ ! -d "$base" ]; }; then echo "STAGE-FAIL not-a-directory $base"; exit 3; fi
mkdir -p "$base" && chown root:root "$base" && chmod 755 "$base" || { echo "STAGE-FAIL mkdir $base"; exit 3; }
aside=""
for e in "$base"/releases "$base"/current "$base"/.current-*; do
  [ -e "$e" ] || [ -L "$e" ] || continue
  if [ -z "$aside" ]; then
    aside="$base/attic/$ts-stage"
    mkdir -p "$base/attic" && chown root:root "$base/attic" && chmod 755 "$base/attic" && mkdir -m 755 "$aside" \
      || { echo "STAGE-FAIL mkdir-aside $aside"; exit 3; }
  fi
  mv "$e" "$aside/" || { echo "STAGE-FAIL move-aside $e"; exit 3; }
  echo "MOVED-ASIDE ${e#"$base"/} -> attic/$ts-stage/${e##*/}"
done
[ -n "$aside" ] && echo "ASIDE $aside" || echo "ASIDE none (nothing from an earlier attempt)"
mkdir -m 755 "$base/releases" && chown root:root "$base/releases" || { echo "STAGE-FAIL mkdir-releases"; exit 3; }
dest="$base/releases/$name"
tmp="$base/releases/.staging-$name-$ts-$$"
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
echo "STAGE-LISTED"
