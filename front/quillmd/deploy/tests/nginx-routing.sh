#!/usr/bin/env bash
# nginx-routing.sh [--live] - quillfront beside a whole nginx configuration set, in throwaway
# nginx:1.24.0-alpine containers (the host's nginx version) with --network none, dummy certificates
# and scratch folders. Never a write anywhere but the scratch folder and the throwaway containers.
#
#   default   the fixture set: the host's nginx.conf and mime.types, the quillmd vhost as the act's
#             baseline, the test co-tenants (one of them first on 0.0.0.0:443, one first on [::]:443)
#   --live    THE LIVE SET: every file /etc/nginx loads, bind-mounted READ-ONLY into the container;
#             every certificate, key, dhparam and password file it names replaced by a dummy (none
#             of them is read); certbot's options file by a stand-in with certbot's defaults
#
# For each set, three variants, each run before and after quillfront is added:
#   normal     nginx -t passes before and after; the warnings added are exactly the 4 declared
#              'conflicting server name ... ignored'; the routes (nginx's own rule: per socket, the
#              first server naming a host keeps it; the first server on a socket is its default) move
#              exactly quillmd.com and www.quillmd.com on 0.0.0.0:443 and [::]:443 from the quillmd
#              vhost to quillfront and nothing else; at runtime, through a curl container sharing the
#              nginx container's network, those 4 answer with the page's bytes and every other name on
#              every socket (and an unknown name on each) answers exactly as before
#   late-name  negative control: the same file enabled as "zz-quillfront" (it sorts after quillmd)
#              wins no name at all, statically and at runtime: the sort order is what makes it win
#   broken     negative control: quillfront with one "{" removed fails nginx -t
# The normal variant also runs nginx -t with quillfront ALONE in sites-enabled (it uses no map or
# variable of the quillmd vhost: D467), and probes an old site's path (/privacy) on the 4 pairs:
# after, a 301 to "/" from quillfront; before, not a 301 (the quillmd vhost's proxy).
# --live also checks the quillmd vhost's sha256 is QUILLMD_VHOST_AFTER before and after, and, once the first act has
# run (2026-11-29), that the live quillfront is the repository's file and link: the live set is then planned without
# it as the "before" set, and with the repository's file (those very bytes) as the "after" set.
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
MODE=fixtures; [ "${1:-}" = --live ] && MODE=live
CURL_IMAGE="${QF_CURL_IMAGE:-alpine/curl:latest}"
echo "── nginx routing ($MODE set) in $NGINX_IMAGE, probes from $CURL_IMAGE"
command -v docker >/dev/null && command -v openssl >/dev/null || { no "docker and openssl are needed"; exit 1; }
S="$(new_scratch "routing-$MODE")"
CONTAINERS=()
cleanup() { local c; for c in "${CONTAINERS[@]}"; do timeout 30 docker rm -f "$c" >/dev/null 2>&1; done; }
trap cleanup EXIT
AFTER_PIN="$(python3 -I -B "$DEPLOY_DIR/frontdeploy.py" cpt-pin --repo "$SRC_ROOT" 2>/dev/null | sed -n 's/^QUILLMD_VHOST_AFTER //p')"
if [ "$MODE" = live ]; then
  LIVE_SHA_BEFORE="$(sha256sum < /etc/nginx/sites-available/quillmd | cut -d' ' -f1)"
  expect "live: the quillmd vhost is QUILLMD_VHOST_AFTER before the test ($AFTER_PIN)" test -n "$AFTER_PIN" -a "$LIVE_SHA_BEFORE" = "$AFTER_PIN"
fi
openssl dhparam -dsaparam -out "$S/dhparam.pem" 2048 >/dev/null 2>&1 || { no "a dummy dhparam"; exit 1; }

run_variant() {
  local variant="$1" V="$S/$1"
  mkdir -p "$V/www-current/fonts" "$V/se-before" "$V/se-after" "$V/empty"
  printf '<!doctype html><title>quillfront marker</title><p>QF-MARKER %s</p>\n' "$variant" > "$V/www-current/index.html"
  python3 -I -B "$T_DIR/routing_lab.py" plan --mode "$MODE" --deploy "$DEPLOY_DIR" --fixtures "$T_DIR/fixtures" \
    --scratch "$V" --variant "$variant" | sed 's/^/    /' || { no "$variant: the plan"; return 1; }
  local -a M=()
  local src dst dir cn cert key kind p name target
  while IFS=$'\t' read -r src dst; do M+=(-v "$src:$dst:ro"); done < "$V/mounts.txt"
  while IFS=$'\t' read -r dir cn cert key; do
    mkdir -p "$V/$dir"
    openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=$cn" -keyout "$V/$dir/key.pem" -out "$V/$dir/cert.pem" >/dev/null 2>&1 \
      || { no "$variant: dummy certificate $cn"; return 1; }
    chmod 644 "$V/$dir/key.pem"   # a throwaway key, readable by the container's nginx
    M+=(-v "$V/$dir/cert.pem:$cert:ro" -v "$V/$dir/key.pem:$key:ro")
  done < "$V/certs.txt"
  while IFS=$'\t' read -r kind p; do
    if [ "$kind" = dhparam ]; then M+=(-v "$S/dhparam.pem:$p:ro"); else : > "$V/empty-$(printf '%s' "$p" | tr '/' '_')"; M+=(-v "$V/empty-$(printf '%s' "$p" | tr '/' '_'):$p:ro"); fi
  done < "$V/dummies.txt"
  while IFS=$'\t' read -r name target; do ln -s "$target" "$V/se-before/$name"; ln -s "$target" "$V/se-after/$name"; done < "$V/links.txt"
  local qf_name qf_src
  qf_name="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["qf_name"])' "$V/plan.json")"
  qf_src="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["qf_src"])' "$V/plan.json")"
  ln -s "/etc/nginx/sites-available/$qf_name" "$V/se-after/$qf_name"
  local -a MB=("${M[@]}" -v "$V/se-before:/etc/nginx/sites-enabled:ro" -v "$V/empty:/etc/nginx/modules-enabled:ro")
  local -a MA=("${M[@]}" -v "$V/se-after:/etc/nginx/sites-enabled:ro" -v "$V/empty:/etc/nginx/modules-enabled:ro"
               -v "$qf_src:/etc/nginx/sites-available/$qf_name:ro")
  [ "$MODE" = live ] && MB+=(-v "$V/empty:/etc/nginx/conf.d:ro") && MA+=(-v "$V/empty:/etc/nginx/conf.d:ro")
  local prep='adduser -S -D -H -G www-data www-data 2>/dev/null; mkdir -p /var/log/nginx'
  timeout 120 docker run --rm --network none --pull=never "${MB[@]}" "$NGINX_IMAGE" sh -c "$prep; nginx -t 2>&1; echo NGINX-T-RC=\$?" > "$V/nginx-t-before.out" 2>&1
  timeout 120 docker run --rm --network none --pull=never "${MA[@]}" "$NGINX_IMAGE" sh -c "$prep; nginx -t 2>&1; echo NGINX-T-RC=\$?" > "$V/nginx-t-after.out" 2>&1
  if [ "$variant" = normal ]; then   # quillfront alone in sites-enabled: it needs no other vhost (D467: no map of the quillmd vhost)
    mkdir -p "$V/se-alone"; ln -s "/etc/nginx/sites-available/$qf_name" "$V/se-alone/$qf_name"
    local -a ML=("${M[@]}" -v "$V/se-alone:/etc/nginx/sites-enabled:ro" -v "$V/empty:/etc/nginx/modules-enabled:ro"
                 -v "$qf_src:/etc/nginx/sites-available/$qf_name:ro")
    [ "$MODE" = live ] && ML+=(-v "$V/empty:/etc/nginx/conf.d:ro")
    timeout 120 docker run --rm --network none --pull=never "${ML[@]}" "$NGINX_IMAGE" sh -c "$prep; nginx -t 2>&1; echo NGINX-T-RC=\$?" > "$V/nginx-t-alone.out" 2>&1
  fi
  if [ "$variant" != broken ]; then
    local which c i
    for which in before after; do
      c="qf-route-$$-$variant-$which"; CONTAINERS+=("$c")
      local -a MM; if [ "$which" = before ]; then MM=("${MB[@]}"); else MM=("${MA[@]}"); fi
      timeout 60 docker run -d --name "$c" --label quillmd-front-test=1 --network none --pull=never "${MM[@]}" "$NGINX_IMAGE" \
        sh -c "$prep; exec nginx -g 'daemon off;'" >/dev/null || { no "$variant: start nginx ($which)"; return 1; }
      for i in $(seq 1 40); do timeout 5 docker exec "$c" test -s /run/nginx.pid 2>/dev/null && break; sleep 0.25; done
      timeout 300 docker run --rm --network "container:$c" --pull=never -v "$T_DIR/routing-probe.sh:/lab/probe.sh:ro" \
        -v "$V/probes.txt:/lab/probes.txt:ro" --entrypoint /bin/sh "$CURL_IMAGE" /lab/probe.sh /lab/probes.txt > "$V/probes-$which.txt" 2>&1
      timeout 30 docker rm -f "$c" >/dev/null 2>&1
    done
  fi
  echo "  · variant $variant:"
  python3 -I -B "$T_DIR/routing_lab.py" judge --deploy "$DEPLOY_DIR" --scratch "$V" > "$V/judge.txt" 2>&1; local rc=$?
  sed 's/^/  /' "$V/judge.txt"
  PASS=$((PASS + $(grep -c '^  PASS' "$V/judge.txt"))); FAIL=$((FAIL + $(grep -c '^  FAIL' "$V/judge.txt")))
  [ "$rc" -eq 0 ] || [ "$(grep -c '^  FAIL' "$V/judge.txt")" -gt 0 ] || no "$variant: the judge exited $rc"
}
for v in normal late-name broken; do run_variant "$v"; done
if [ "$MODE" = live ]; then
  LIVE_SHA_AFTER="$(sha256sum < /etc/nginx/sites-available/quillmd | cut -d' ' -f1)"
  expect "live: the quillmd vhost is still QUILLMD_VHOST_AFTER after the test" test "$LIVE_SHA_AFTER" = "$AFTER_PIN"
  if [ -e /etc/nginx/sites-available/quillfront ] || [ -L /etc/nginx/sites-enabled/quillfront ]; then
    # the first act has run (2026-11-29 10:23Z): the live quillfront must be the repository's, which the update act requires
    expect "live: the installed quillfront is the repository's nginx/quillfront, byte for byte, and its link the declared one" \
      test "$(sha256sum < /etc/nginx/sites-available/quillfront | cut -d' ' -f1)" = "$(fsha "$DEPLOY_DIR/nginx/quillfront")" \
        -a "$(readlink /etc/nginx/sites-enabled/quillfront)" = /etc/nginx/sites-available/quillfront
  else
    expect "live: nothing under /etc/nginx/sites-enabled or sites-available is named quillfront" \
      test ! -e /etc/nginx/sites-available/quillfront -a ! -L /etc/nginx/sites-enabled/quillfront
  fi
fi
cleanup; CONTAINERS=()
expect "no test container is left" test -z "$(docker ps -aq --filter "name=qf-route-$$-")"
echo "  scratch: $S"
summary "nginx routing ($MODE)"
