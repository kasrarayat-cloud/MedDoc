# lib.sh - shared by the act's tests (bash, sourced). Nothing here touches the live host: a test
# host is a throwaway nginx container laid out like the real one, its /etc/nginx, /var/www and /run
# on throwaway docker volumes (so the act's root steps reach it the way production's reach the
# host: one named container per step, docker create + start -a, here --volumes-from the test host
# and in its pid namespace), scratch lives under $QF_SCRATCH (default ~/quillmd-front-tests), and
# every scratch git repository is fenced off with GIT_CEILING_DIRECTORIES.
set -uo pipefail
T_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
DEPLOY_DIR="$(cd "$T_DIR/.." && pwd -P)"
SRC_ROOT="${QF_SRC_ROOT:-$(cd "$DEPLOY_DIR/../../.." && pwd -P)}"
SITE_SRC="${QF_SITE:-$SRC_ROOT/front/quillmd/site}"
NGINX_IMAGE="${QF_NGINX_IMAGE:-nginx:1.24.0-alpine}"   # the host runs nginx 1.24.0
SCRATCH_PARENT="${QF_SCRATCH:-$HOME/quillmd-front-tests}"
DECL_REL=docs/foundation/mutations/20261129-quillmd-front-page.md
UPDATE_DECL_REL=docs/foundation/mutations/20261129-quillmd-front-page-update-1.md
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR GIT_ALTERNATE_OBJECT_DIRECTORIES
mkdir -p "$SCRATCH_PARENT"
export GIT_CEILING_DIRECTORIES="$SCRATCH_PARENT"
PASS=0; FAIL=0

ok() { PASS=$((PASS + 1)); echo "  PASS  $*"; }
no() { FAIL=$((FAIL + 1)); echo "  FAIL  $*"; }
expect() { local what="$1"; shift; if "$@"; then ok "$what"; else no "$what"; fi; }
not() { ! "$@"; }
new_scratch() { mktemp -d "$SCRATCH_PARENT/$1-XXXXXX"; }
summary() { echo "  ── $1: $PASS passed, $FAIL failed"; [ "$FAIL" -eq 0 ]; }
fsha() { sha256sum < "$1" | cut -d' ' -f1; }
gitc() { git -C "$1" -c core.hooksPath=/dev/null -c user.name=qf-test -c user.email=qf-test@invalid -c commit.gpgsign=false "${@:2}"; }
budget_secs() { bash "$DEPLOY_DIR/act.sh" --budget | sed -n 's/^RULED_ACT_MAX_SECS=//p'; }

# make_checkout <dest>: a clean git checkout like the act's - the deploy folder, the site, the
# door and its libraries, check-cotenants.sh, CPT Studio's installer (its vhost pin), and the
# declaration with the lead's two fill steps applied (render-vhost, manifest).
make_checkout() {
  local dest="$1" p
  mkdir -p "$dest/front/quillmd" "$dest/scripts/lib" "$dest/docs/foundation/mutations" "$dest/cpt-studio/ops" || return 1
  cp -a "$DEPLOY_DIR" "$dest/front/quillmd/deploy" && cp -a "$SITE_SRC" "$dest/front/quillmd/site" || return 1
  for p in scripts/run-ruled-mutation.sh scripts/lib/declaration.sh scripts/lib/run-watched.sh scripts/check-cotenants.sh \
           cpt-studio/ops/install.py "$DECL_REL"; do
    cp -p "$SRC_ROOT/$p" "$dest/$p" || return 1
  done
  if ! (cd "$dest" && python3 -I -B front/quillmd/deploy/frontdeploy.py check-site --repo . >/dev/null); then
    echo "  WARNING: the staged quillfront is stale for this site (or check-site refuses it): the tests"
    echo "           re-render it in their copy. Run 'frontdeploy.py render-vhost --repo . --write' before committing."
  fi
  (cd "$dest" && python3 -I -B front/quillmd/deploy/frontdeploy.py render-vhost --repo . --write >/dev/null \
    && python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --write-declaration "$DECL_REL" >/dev/null) || return 1
  git -C "$dest" init -q || return 1
  gitc "$dest" add -A || return 1
  gitc "$dest" commit -q -m "test checkout of the QuillMD front page act" || return 1
}

# make_update_checkout <dest> [<site dir> [<previous release> <its site-tree>]]: a clean git checkout like the UPDATE
# act's - the deploy folder, the site (the repository's, or the one given), the door and its libraries,
# check-cotenants.sh, CPT Studio's installer, and the update declaration with its two fill steps applied (render-vhost,
# manifest --kind update). The declaration names the live host's previous release, which PRE holds current to; on a
# test host the first act installed another one, so a test that ships to it names that release (and its site-tree).
make_update_checkout() {
  local dest="$1" site="${2:-$SITE_SRC}" prev="${3:-}" prev_tree="${4:-}" p
  mkdir -p "$dest/front/quillmd" "$dest/scripts/lib" "$dest/docs/foundation/mutations" "$dest/cpt-studio/ops" || return 1
  cp -a "$DEPLOY_DIR" "$dest/front/quillmd/deploy" && cp -a "$site" "$dest/front/quillmd/site" || return 1
  for p in scripts/run-ruled-mutation.sh scripts/lib/declaration.sh scripts/lib/run-watched.sh scripts/check-cotenants.sh \
           cpt-studio/ops/install.py "$UPDATE_DECL_REL"; do
    cp -p "$SRC_ROOT/$p" "$dest/$p" || return 1
  done
  if [ -n "$prev" ]; then
    python3 -I - "$dest/$UPDATE_DECL_REL" "$prev" "$prev_tree" <<'PY' || return 1
import re, sys
p, name, tree = sys.argv[1:4]
assert re.fullmatch(r'[0-9a-f]{12}', name) and re.fullmatch(r'[0-9a-f]{64}', tree), 'a release name and a site-tree'
line = re.compile(r'^<!-- quillmd-front-previous: releases/[0-9a-f]{12} site-tree=[0-9a-f]{64} -->$', re.M)
t = open(p, encoding='utf-8').read()
assert len(line.findall(t)) == 1, 'the declaration\'s previous-release line, once'
want = '<!-- quillmd-front-previous: releases/%s site-tree=%s -->' % (name, tree)
open(p, 'w', encoding='utf-8').write(line.sub(lambda m: want, t))
assert open(p, encoding='utf-8').read().count(want) == 1, 'the previous-release line was not written'
PY
  fi
  (cd "$dest" && python3 -I -B front/quillmd/deploy/frontdeploy.py render-vhost --repo . --write >/dev/null \
    && python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --kind update --write-declaration "$UPDATE_DECL_REL" >/dev/null) || return 1
  git -C "$dest" init -q || return 1
  gitc "$dest" add -A || return 1
  gitc "$dest" commit -q -m "test checkout of the QuillMD front page update act" || return 1
}
update_budget_secs() { bash "$DEPLOY_DIR/act-update.sh" --budget | sed -n 's/^RULED_ACT_MAX_SECS=//p'; }
# release_of <checkout>: the release the update act names for that checkout's site (its manifest's release row)
release_of() { (cd "$1" && python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --kind update | sed -n 's|^release  *.*/releases/\([0-9a-f]\{12\}\) .*|\1|p'); }
# tree_of <checkout>: the site-tree sha256 of that checkout's site (its update manifest's site-tree row)
tree_of() { (cd "$1" && python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --kind update | sed -n 's/^site-tree  *sha256=\([0-9a-f]\{64\}\)$/\1/p'); }

# make_certs <dir>: a throwaway CA and a leaf for every test name (2 days)
make_certs() {
  local d="$1"
  openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=quillmd-front test CA" \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -keyout "$d/ca.key" -out "$d/ca.pem" >/dev/null 2>&1 || return 1
  openssl req -newkey rsa:2048 -nodes -subj "/CN=quillmd.com" -keyout "$d/privkey.pem" -out "$d/leaf.csr" >/dev/null 2>&1 || return 1
  printf '%s\n' "subjectAltName=DNS:quillmd.com,DNS:www.quillmd.com,DNS:app.quillmd.com,DNS:admin.quillmd.com,DNS:pro.quillmd.com,DNS:cpt.quillmd.com,DNS:cotenant.test,DNS:www.cotenant.test,DNS:v6.cotenant.test" \
    "basicConstraints=CA:FALSE" "keyUsage=critical,digitalSignature,keyEncipherment" "extendedKeyUsage=serverAuth" > "$d/leaf.ext"
  openssl x509 -req -in "$d/leaf.csr" -CA "$d/ca.pem" -CAkey "$d/ca.key" -CAcreateserial -days 2 \
    -extfile "$d/leaf.ext" -out "$d/leaf.pem" >/dev/null 2>&1 || return 1
  cat "$d/leaf.pem" "$d/ca.pem" > "$d/fullchain.pem"
  chmod 644 "$d/privkey.pem"; chmod 600 "$d/ca.key"   # a throwaway key the container's root reads
}

# start_host <container-name> <scratch>: a throwaway nginx laid out like the host: the host's
# nginx.conf and mime.types verbatim, the baseline quillmd vhost in sites-available with the same
# relative sites-enabled link, /etc/nginx/snippets, /etc/nginx/vhost-backups, the stand-ins for
# Caddy and the doctor app (conf.d), a stand-in CPT Studio vhost, the test co-tenants (one first on
# 0.0.0.0:443, one first on [::]:443). Its /etc/nginx, /var/www and /run are docker volumes named
# after it. Published on 127.0.0.1 only.
start_host() {
  local name="$1" s="$2"
  mkdir -p "$s/seed/sites" "$s/seed/snippets" "$s/certs" "$s/conf.d" "$s/empty" || return 1
  [ -f "$s/certs/fullchain.pem" ] || make_certs "$s/certs" || { echo "  cannot make test certificates"; return 1; }
  cp -p "$DEPLOY_DIR/nginx/quillmd.baseline" "$s/seed/sites/quillmd"
  cp -p "$T_DIR/fixtures/sites/"* "$s/seed/sites/"
  cp -p "$T_DIR/fixtures/snippets/"* "$s/seed/snippets/"
  cp -p "$T_DIR/fixtures/conf.d/"* "$s/conf.d/"
  timeout 30 docker run --rm --pull=never --network none "$NGINX_IMAGE" cat /etc/passwd > "$s/seed/passwd" || return 1
  grep -q '^www-data:' "$s/seed/passwd" || echo 'www-data:x:82:82:www-data:/var/www:/sbin/nologin' >> "$s/seed/passwd"
  cat > "$s/seed/setup.sh" <<'EOF'
set -e
mkdir -p /etc/nginx/sites-available /etc/nginx/sites-enabled /etc/nginx/snippets /etc/nginx/vhost-backups \
         /etc/nginx/modules-enabled /var/www/certbot /var/log/nginx
cp /seed/sites/* /etc/nginx/sites-available/
for f in /seed/sites/*; do
  n=${f##*/}
  if [ "$n" = quillmd ]; then ln -s ../sites-available/quillmd /etc/nginx/sites-enabled/quillmd
  else ln -s "/etc/nginx/sites-available/$n" "/etc/nginx/sites-enabled/$n"; fi
done
cp /seed/snippets/* /etc/nginx/snippets/
echo "# TEST ONLY: an old backup, as the host has two" > /etc/nginx/vhost-backups/quillmd.bak-test
chmod 644 /etc/nginx/sites-available/* /etc/nginx/snippets/* /etc/nginx/vhost-backups/*
EOF
  local v
  for v in etc www run; do timeout 30 docker volume create --label quillmd-front-test=1 "$name-$v" >/dev/null || return 1; done
  timeout 60 docker run -d --name "$name" --label quillmd-front-test=1 --pull=never --network bridge \
    -p 127.0.0.1::80 -p 127.0.0.1::443 \
    -v "$name-etc:/etc/nginx" -v "$name-www:/var/www" -v "$name-run:/run" \
    -v "$s/seed:/seed:ro" -v "$s/certs:/etc/letsencrypt/live/quillmd.com:ro" -v "$s/conf.d:/etc/nginx/conf.d:ro" \
    -v "$T_DIR/fixtures/host-nginx.conf:/etc/nginx/nginx.conf:ro" \
    -v "$T_DIR/fixtures/host-mime.types:/etc/nginx/mime.types:ro" \
    -v "$s/seed/passwd:/etc/passwd:ro" \
    "$NGINX_IMAGE" sh -c 'sh /seed/setup.sh && sleep 1 && exec nginx -g "daemon off;"' >/dev/null || return 1
  local i
  for i in $(seq 1 40); do
    if timeout 5 docker exec "$name" sh -c 'test -s /run/nginx.pid' 2>/dev/null; then
      H_P80="$(docker port "$name" 80/tcp | head -n 1 | sed 's/.*://')"
      H_P443="$(docker port "$name" 443/tcp | head -n 1 | sed 's/.*://')"
      return 0
    fi
    sleep 0.5
  done
  echo "  the test host $name did not start:"; docker logs "$name" 2>&1 | tail -n 20
  return 1
}
stop_host() {
  timeout 30 docker rm -f "$1" >/dev/null 2>&1 || true
  local v; for v in etc www run; do timeout 30 docker volume rm -f "$1-$v" >/dev/null 2>&1 || true; done
}
in_host() { local c="$1"; shift; timeout 30 docker exec "$c" sh -c "$*"; }
etc_listing() {  # every file and link under the test host's /etc/nginx: type, mode, owner, sha256 or target
  in_host "$1" 'find /etc/nginx \( -type f -o -type l \) | LC_ALL=C sort | while read -r p; do
    if [ -L "$p" ]; then echo "L $p -> $(readlink "$p")"; else echo "F $(stat -c "%a %u %g" "$p") $(sha256sum < "$p" | cut -d" " -f1) $p"; fi; done'
}

# run_act <container> <checkout> <scratch> <log> [--dry-run] [VAR=value ...]:
# the act in test mode, through the copy of the door (or, with --dry-run, alone)
run_act() {
  local c="$1" co="$2" s="$3" log="$4"; shift 4
  local dry=0
  if [ "${1:-}" = --dry-run ]; then dry=1; shift; fi
  local p80 p443
  p80="$(docker port "$c" 80/tcp | head -n 1 | sed 's/.*://')"; p443="$(docker port "$c" 443/tcp | head -n 1 | sed 's/.*://')"
  local -a envs=(ACT_MODE=test ACT_TEST_CONTAINER="$c" ACT_TEST_ADDR=127.0.0.1 ACT_TEST_PORTMAP="80=$p80,443=$p443"
                 ACT_TEST_CAFILE="$s/certs/ca.pem" ACT_TEST_CONF_DIR="$s/seed/sites" ACT_TEST_CONFD_DIR="$s/conf.d"
                 ACT_RECEIPTS_DIR="$s/receipts" RULED_ACT_MAX_SECS="${QF_MAX_SECS:-$(budget_secs)}" RULED_ACT_POLL=1 "$@")
  if [ "$dry" = 1 ]; then
    (cd "$co" && env "${envs[@]}" timeout 600 bash front/quillmd/deploy/act.sh --dry-run "$co") > "$log" 2>&1
  else
    (cd "$co" && env "${envs[@]}" timeout 3700 bash scripts/run-ruled-mutation.sh --declaration "$DECL_REL" \
      -- bash front/quillmd/deploy/act.sh "$co") > "$log" 2>&1
  fi
}

# run_update_act <container> <checkout> <scratch> <log> [--dry-run] [VAR=value ...]:
# the UPDATE act in test mode, through the copy of the door (or, with --dry-run, alone)
run_update_act() {
  local c="$1" co="$2" s="$3" log="$4"; shift 4
  local dry=0
  if [ "${1:-}" = --dry-run ]; then dry=1; shift; fi
  local p80 p443
  p80="$(docker port "$c" 80/tcp | head -n 1 | sed 's/.*://')"; p443="$(docker port "$c" 443/tcp | head -n 1 | sed 's/.*://')"
  local -a envs=(ACT_MODE=test ACT_TEST_CONTAINER="$c" ACT_TEST_ADDR=127.0.0.1 ACT_TEST_PORTMAP="80=$p80,443=$p443"
                 ACT_TEST_CAFILE="$s/certs/ca.pem" ACT_TEST_CONF_DIR="$s/seed/sites" ACT_TEST_CONFD_DIR="$s/conf.d"
                 ACT_RECEIPTS_DIR="$s/receipts" RULED_ACT_MAX_SECS="${QF_MAX_SECS:-$(update_budget_secs)}" RULED_ACT_POLL=1 "$@")
  if [ "$dry" = 1 ]; then
    (cd "$co" && env "${envs[@]}" timeout 600 bash front/quillmd/deploy/act-update.sh --dry-run "$co") > "$log" 2>&1
  else
    (cd "$co" && env "${envs[@]}" timeout 2400 bash scripts/run-ruled-mutation.sh --declaration "$UPDATE_DECL_REL" \
      -- bash front/quillmd/deploy/act-update.sh "$co") > "$log" 2>&1
  fi
}

# curl_host <container> <host> <path> [curl args...]: through the test host's 443 with the real name
curl_host() {
  local c="$1" h="$2" path="$3"; shift 3
  local p443; p443="$(docker port "$c" 443/tcp | head -n 1 | sed 's/.*://')"
  curl -s -m 10 --cacert "$S/certs/ca.pem" --resolve "$h:$p443:127.0.0.1" "$@" "https://$h:$p443$path"
}
