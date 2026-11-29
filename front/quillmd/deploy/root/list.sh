# list.sh <sha12> - READ-ONLY: the release directory listed as qf_list_tree does,
# read as the invoking user (production: not root, so it proves what the nginx
# workers can read). Writes nothing.
name=${1:-}
case "$name" in ''|*[!0-9a-f]*) echo "LIST-FAIL bad-name"; exit 3 ;; esac
d=/var/www/quillmd-front/releases/$name
[ -d "$d" ] && [ ! -L "$d" ] || { echo "LIST-FAIL no-release $d"; exit 3; }
echo "ROOT $(stat -c '%a %u %g' "$d")"
qf_list_tree "$d"
echo "CURRENT $(readlink /var/www/quillmd-front/current 2>/dev/null || echo none)"
echo "LIST-DONE"
