#!/usr/bin/env bash
# e2e.sh - the whole act, through a copy of the ruled-act door, against throwaway nginx containers
# laid out like the host (tests/lib.sh start_host). Nothing here reaches the live host: the act runs
# with ACT_MODE=test, every root step is one named container (docker create + start -a) on the test
# host's own volumes and in its pid namespace, every probe goes to its published ports.
#   happy            exit 0; quillfront's file and link the declared bytes and nothing else new under
#                    /etc/nginx; the quillmd vhost untouched; the page over HTTPS; the old site's paths
#                    a 301 to "/" from nginx, not via Caddy (D467); the browser check
#   rerun            on the changed host: exit 1, nothing changed
#   fault-reload     a fault after the reload: exit 4, quillfront moved aside, the old site back (its
#                    pages through Caddy again)
#   new-commit       (F-3) on that host, a NEW commit: PRE accepts the earlier attempt's release and
#                    current, STAGE moves them aside into attic/<UTC>-stage/, exit 0
#   real-content     a staged file altered after STAGE: POST catches the bytes, exit 4
#   vhost-raced      the quillmd vhost changed between PRE and the install: exit 3, nothing written
#   third-party      quillfront's file changed by someone else before the rollback: exit 5, left alone
#   fault-install    a fault after the install, before any reload: exit 4, reloaded only because
#                    /etc/nginx is exactly as PRE read it; then a rerun passes (exit 0)
#   etc-before       (F-4) a co-tenant file changed after PRE, before the reload: exit 4, NOT reloaded
#   pending-edit     (F-4) a file under /etc/nginx changed after the workers started: PRE refuses
#   etc-after        (F-4) a snippet changed after the reload: POST's listing catches it, exit 4
#   dry-run          the dry-run on a fresh host: exit 0, the host unchanged
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
echo "── end to end, through the door, against throwaway hosts ($NGINX_IMAGE)"
command -v docker >/dev/null && command -v curl >/dev/null && command -v openssl >/dev/null || { no "docker, curl and openssl are needed"; exit 1; }
RUN="$(new_scratch e2e)"
CO="$RUN/checkout"
make_checkout "$CO" || { no "make the test checkout"; summary e2e; exit 1; }
SHA12="$(git -C "$CO" rev-parse --verify HEAD | cut -c1-12)"
QM="$(fsha "$DEPLOY_DIR/nginx/quillmd.baseline")"; QF="$(fsha "$CO/front/quillmd/deploy/nginx/quillfront")"
INDEX="$(fsha "$CO/front/quillmd/site/index.html")"
echo "  checkout $CO (HEAD $SHA12); the quillmd vhost stays $QM; quillfront $QF; RULED_ACT_MAX_SECS=$(budget_secs)"
CONTAINERS=()
cleanup() { local c; for c in "${CONTAINERS[@]}"; do stop_host "$c"; done; }
trap cleanup EXIT

host_qm() { in_host "$1" "sha256sum < /etc/nginx/sites-available/quillmd | cut -d' ' -f1"; }
qf_state() { in_host "$1" 'if [ -f /etc/nginx/sites-available/quillfront ]; then printf "file:%s " "$(sha256sum < /etc/nginx/sites-available/quillfront | cut -d" " -f1)"; else printf "file:absent "; fi
  if [ -L /etc/nginx/sites-enabled/quillfront ]; then printf "link:%s" "$(readlink /etc/nginx/sites-enabled/quillfront)"; else printf "link:absent"; fi'; }
log_has() { grep -q -- "$2" "$1"; }
exit_is() { local want="$1" log="$2" got; got="$(sed -n 's/^.*RULED MUTATION — FINISHED at .*, exit \([0-9]*\)$/\1/p' "$log" | tail -n 1)"
  [ -z "$got" ] && got="$(sed -n 's/^.*RESULT: exit \([0-9]*\):.*/\1/p' "$log" | tail -n 1)"
  [ "$got" = "$want" ] || { echo "      (exit was '${got:-none}'; the log is $log)"; return 1; }; }
no_stale_budget() { ! grep -q 'BUDGET TABLE OUT OF DATE' "$1"; }
no_step_containers() { [ -n "$1" ] && [ -z "$(docker ps -a --format '{{.Names}}' | grep -E -- "^qf-act-[0-9t]+z-$1-" || true)" ]; }
workers_of() { in_host "$1" 'for d in /proc/[0-9]*; do s=$(cat $d/stat 2>/dev/null) || continue; r=${s##*) }; set -- $r; [ "$2" = 1 ] && echo ${d#/proc/}; done | sort | tr "\n" " "'; }
act_pid_of() { sed -n 's/^.*receipts: .*\/[0-9]*T[0-9]*Z-\([0-9]*\)$/\1/p' "$1" | head -n 1; }
answer_of() {  # answer_of <container> <host> <path>: "<status> <location or -> via=<count of via headers>"
  local f; f="$(mktemp "$S/hdr-XXXXXX")"
  curl_host "$1" "$2" "$3" -D "$f" -o /dev/null
  printf '%s %s via=%s' "$(sed -n '1s/^HTTP\/[0-9.]* \([0-9]*\).*/\1/p' "$f")" \
    "$(sed -n 's/^[Ll]ocation: *//p' "$f" | tr -d '\r' | head -n 1 | grep . || echo -)" "$(grep -ci '^via:' "$f")"
}
OLD_PATHS="/privacy /terms /pricing /hipaa /_next/static/chunks/test-old.css /index.html /about /no-such-page /fonts"
fresh() {  # fresh <tag>: a new host; sets C and S
  C="qf-e2e-$1-$$"; S="$RUN/$1"; mkdir -p "$S"
  cp -a "$RUN/certs" "$S/certs" 2>/dev/null || true
  start_host "$C" "$S" || { no "start the test host for $1"; return 1; }
  CONTAINERS+=("$C")
}
mkdir -p "$RUN/certs" && make_certs "$RUN/certs" || { no "test certificates"; exit 1; }

# ── happy ────────────────────────────────────────────────────────────────────
echo "  · happy"
fresh happy || exit 1
HAPPY_C="$C"; HAPPY_S="$S"
etc_listing "$C" > "$S/etc-before.txt"
run_act "$C" "$CO" "$S" "$S/act.log"
etc_listing "$C" > "$S/etc-after.txt"
expect "happy: the act exits 0 through the door" exit_is 0 "$S/act.log"
expect "happy: the door printed the declaration and its manifest" log_has "$S/act.log" 'quillmd-front manifest v2'
expect "happy: the quillmd vhost is untouched (QUILLMD_VHOST_AFTER)" test "$(host_qm "$C")" = "$QM"
expect "happy: quillfront is the declared file and its link" test "$(qf_state "$C")" = "file:$QF link:/etc/nginx/sites-available/quillfront"
expect "happy: quillfront is 644 root:root" test "$(in_host "$C" 'stat -c "%a %u %g" /etc/nginx/sites-available/quillfront')" = "644 0 0"
expect "happy: /etc/nginx differs from before by exactly quillfront's two paths" \
  test "$(diff "$S/etc-before.txt" "$S/etc-after.txt" | grep '^[<>]' | sed 's/ [0-9a-f]\{64\} / SHA /')" = "> F 644 0 0 SHA /etc/nginx/sites-available/quillfront
> L /etc/nginx/sites-enabled/quillfront -> /etc/nginx/sites-available/quillfront"
expect "happy: current -> releases/$SHA12" test "$(in_host "$C" 'readlink /var/www/quillmd-front/current')" = "releases/$SHA12"
expect "happy: the release is root-owned, dirs 755, files 644" \
  test "$(in_host "$C" "find /var/www/quillmd-front/releases/$SHA12 \( -type d ! -perm 755 \) -o \( -type f ! -perm 644 \) -o ! -user root | wc -l")" = 0
expect "happy: nginx -t added exactly the 4 declared warnings" log_has "$S/act.log" 'adds exactly the 4 declared warning(s)'
expect "happy: the listing before the reload and after POST matched PRE's, quillfront aside" \
  test "$(grep -c "the act's two paths present as declared" "$S/act.log")" -ge 2
expect "happy: the freshness check passed" log_has "$S/act.log" 'changed after the running workers started (.*margin'
expect "happy: the reload was confirmed by new workers" log_has "$S/act.log" 'RELOAD-CONFIRMED'
curl_host "$C" quillmd.com / -D "$S/h-root.txt" -o "$S/b-root.html"
expect "happy: https://quillmd.com/ is index.html, byte for byte" test "$(fsha "$S/b-root.html")" = "$INDEX"
expect "happy: / carries the CSP from the manifest" \
  grep -qiF "content-security-policy: $(sed -n "s/^csp  *//p" "$CO/$DECL_REL" | head -n 1)" "$S/h-root.txt"
expect "happy: / is not via Caddy" bash -c "! grep -qi '^via:' '$S/h-root.txt'"
curl_host "$C" www.quillmd.com /site.js -D "$S/h-js.txt" -o "$S/b-js.js"
expect "happy: https://www.quillmd.com/site.js is site.js" test "$(fsha "$S/b-js.js")" = "$(fsha "$CO/front/quillmd/site/site.js")"
for h in quillmd.com www.quillmd.com; do
  for p in $OLD_PATHS; do
    expect "happy: https://$h$p answers a 301 to / from nginx, not via Caddy (D467)" test "$(answer_of "$C" "$h" "$p")" = "301 / via=0"
  done
done
curl_host "$C" quillmd.com /terms -D "$S/h-terms.txt" -o /dev/null
expect "happy: the 301 carries the page's CSP" grep -qiF "content-security-policy: $(sed -n "s/^csp  *//p" "$CO/$DECL_REL" | head -n 1)" "$S/h-terms.txt"
expect "happy: the 301 is no-cache (a browser asks again rather than keeping it)" grep -qi '^cache-control: no-cache' "$S/h-terms.txt"
expect "happy: a query string is not carried over (/privacy?utm=x -> /)" test "$(answer_of "$C" quillmd.com '/privacy?utm=x')" = "301 / via=0"
expect "happy: /fonts/ is still the page's 404 (its own location, not the 301)" test "$(answer_of "$C" quillmd.com /fonts/)" = "404 - via=0"
expect "happy: POST checked the old site's paths (a 301 to / on both hosts)" log_has "$S/act.log" 'the old site.s paths: a 301 to "/" from nginx, nothing through Caddy'
curl_host "$C" cotenant.test / -o "$S/b-cot.txt"
expect "happy: the foreign co-tenant still answers" grep -q 'a co-tenant' "$S/b-cot.txt"
expect "happy: POST passed every check" log_has "$S/act.log" 'POST: [0-9]* of [0-9]* checks pass'
expect "happy: the receipts hold pre.json, post.json and the three /etc/nginx listings" \
  bash -c "ls '$S/receipts'/*/pre.json '$S/receipts'/*/post.json '$S/receipts'/*/etc-pre.txt '$S/receipts'/*/etc-pre-reload.txt '$S/receipts'/*/etc-post.txt >/dev/null"
expect "happy: every step was inside the budget table" no_stale_budget "$S/act.log"
expect "happy: no step container is left" no_step_containers "$(act_pid_of "$S/act.log")"
if [ -n "${QF_PLAYWRIGHT:-}" ] || node -e "require.resolve('playwright')" >/dev/null 2>&1; then
  P443="$(docker port "$C" 443/tcp | head -n 1 | sed 's/.*://')"
  timeout 180 node "$T_DIR/browser_csp.cjs" "$P443" "$S/browser.json" > "$S/browser.log" 2>&1
  BRC=$?
  sed 's/^/      /' "$S/browser.log" | tail -n 25
  expect "happy: in Chromium the page runs under its CSP with no refusal, no failed request, its fonts from /fonts/" test "$BRC" -eq 0
else
  echo "  SKIP  the browser CSP check: no playwright module (set QF_PLAYWRIGHT=<path to the playwright package>)"
fi

# ── rerun on the changed host ────────────────────────────────────────────────
echo "  · rerun"
C="$HAPPY_C"; S="$HAPPY_S"
etc_listing "$C" > "$S/etc-before-rerun.txt"
run_act "$C" "$CO" "$S" "$S/act-rerun.log"
expect "rerun: refused (exit 1)" exit_is 1 "$S/act-rerun.log"
expect "rerun: refused because quillfront already exists" log_has "$S/act-rerun.log" 'sites-available/quillfront already exists'
expect "rerun: /etc/nginx is unchanged" test "$(etc_listing "$C")" = "$(cat "$S/etc-before-rerun.txt")"

# ── fault after the reload, then a new commit and a rerun (F-3) ─────────────
echo "  · fault-reload"
fresh fault-reload || exit 1
etc_listing "$C" > "$S/etc-before.txt"
run_act "$C" "$CO" "$S" "$S/act.log" ACT_TEST_FAULT=reload
expect "fault-reload: exit 4 (rolled back)" exit_is 4 "$S/act.log"
expect "fault-reload: quillfront's file and link are gone from /etc/nginx" test "$(qf_state "$C")" = "file:absent link:absent"
expect "fault-reload: both were moved aside, not deleted" \
  in_host "$C" 'test -L /var/www/quillmd-front/attic/*-rollback/sites-enabled-quillfront && test -f /var/www/quillmd-front/attic/*-rollback/sites-available-quillfront'
expect "fault-reload: /etc/nginx is exactly as before the act" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
expect "fault-reload: the quillmd vhost was never written" test "$(host_qm "$C")" = "$QM"
expect "fault-reload: the rollback reloaded and confirmed it" test "$(grep -c 'RELOAD-CONFIRMED' "$S/act.log")" -ge 2
curl_host "$C" quillmd.com / -D "$S/h-root.txt" -o "$S/b-root.html"
expect "fault-reload: https://quillmd.com/ is the old site again (via Caddy)" grep -qi '^via: 1.1 Caddy' "$S/h-root.txt"
for h in quillmd.com www.quillmd.com; do
  expect "fault-reload: https://$h/privacy is the old site's page again (200 via Caddy)" test "$(answer_of "$C" "$h" /privacy)" = "200 - via=1"
done
expect "fault-reload: the rollback's own HTTP check passed" log_has "$S/act.log" 'ROLLBACK: [0-9]* of [0-9]* checks pass'
expect "fault-reload: the release stays (inert)" test "$(in_host "$C" 'readlink /var/www/quillmd-front/current')" = "releases/$SHA12"
echo "  · new-commit (F-3: a failed attempt, a new commit, a successful rerun)"
CO2="$RUN/checkout-2"; cp -a "$CO" "$CO2"
printf '\n' >> "$CO2/front/quillmd/deploy/README.md"
gitc "$CO2" commit -q -am "a new commit after the failed attempt (README only: the manifest does not pin it)"
SHA12B="$(git -C "$CO2" rev-parse --verify HEAD | cut -c1-12)"
run_act "$C" "$CO2" "$S" "$S/act-new-commit.log"
expect "new-commit: exit 0 on the host the failed attempt left" exit_is 0 "$S/act-new-commit.log"
expect "new-commit: PRE accepted the earlier attempt's leftovers" log_has "$S/act-new-commit.log" "holds an earlier attempt's leftovers"
expect "new-commit: STAGE moved releases/ and current aside into attic/<UTC>-stage/" \
  bash -c "grep -q 'MOVED-ASIDE releases -> attic/.*-stage/releases' '$S/act-new-commit.log' && grep -q 'MOVED-ASIDE current -> attic/.*-stage/current' '$S/act-new-commit.log'"
expect "new-commit: the old release is kept in that folder" in_host "$C" "test -d /var/www/quillmd-front/attic/*-stage/releases/$SHA12"
expect "new-commit: current -> releases/$SHA12B" test "$(in_host "$C" 'readlink /var/www/quillmd-front/current')" = "releases/$SHA12B"
expect "new-commit: the only release is the new one" test "$(in_host "$C" 'ls /var/www/quillmd-front/releases')" = "$SHA12B"
expect "new-commit: quillfront is in place" test "$(qf_state "$C")" = "file:$QF link:/etc/nginx/sites-available/quillfront"

# ── a real content fault ─────────────────────────────────────────────────────
echo "  · real-content"
fresh real-content || exit 1
run_act "$C" "$CO" "$S" "$S/act.log" \
  ACT_TEST_HOOK_AFTER_STAGE="docker exec $C sh -c 'printf x >> /var/www/quillmd-front/current/index.html'"
expect "real-content: exit 4 (POST caught it, rolled back)" exit_is 4 "$S/act.log"
expect "real-content: POST named the body" log_has "$S/act.log" 'body sha256'
expect "real-content: quillfront is gone from /etc/nginx" test "$(qf_state "$C")" = "file:absent link:absent"

# ── the quillmd vhost changed between PRE and the install ───────────────────
echo "  · vhost-raced"
fresh vhost-raced || exit 1
run_act "$C" "$CO" "$S" "$S/act.log" \
  ACT_TEST_HOOK_BEFORE_INSTALL="docker exec $C sh -c 'echo \"# a third party was here\" >> /etc/nginx/sites-available/quillmd'"
expect "vhost-raced: exit 3 (refused before writing anything under /etc/nginx)" exit_is 3 "$S/act.log"
expect "vhost-raced: the install step said NGINX-UNTOUCHED" log_has "$S/act.log" 'quillmd-vhost-changed.*NGINX-UNTOUCHED'
expect "vhost-raced: the third party's line is still there" in_host "$C" 'tail -n 1 /etc/nginx/sites-available/quillmd | grep -q "a third party was here"'
expect "vhost-raced: quillfront was not written" test "$(qf_state "$C")" = "file:absent link:absent"

# ── a third party changes quillfront's file before the rollback ─────────────
echo "  · third-party"
fresh third-party || exit 1
run_act "$C" "$CO" "$S" "$S/act.log" ACT_TEST_FAULT=post \
  ACT_TEST_HOOK_BEFORE_ROLLBACK="docker exec $C sh -c 'echo \"# changed by someone else\" >> /etc/nginx/sites-available/quillfront'"
expect "third-party: exit 5 (manual action)" exit_is 5 "$S/act.log"
expect "third-party: the restore refused the third state" log_has "$S/act.log" 'file-in-a-third-state'
expect "third-party: the other party's file is left alone" in_host "$C" 'tail -n 1 /etc/nginx/sites-available/quillfront | grep -q "changed by someone else"'
expect "third-party: our link was moved aside first (nginx reads the file only through it)" log_has "$S/act.log" 'LINK-MOVED-ASIDE'
expect "third-party: the link is gone" test "$(qf_state "$C" | sed 's/.*link://')" = absent
expect "third-party: the manual commands were printed" log_has "$S/act.log" 'MANUAL ACTION'

# ── a fault right after the install (both paths written, never reloaded) ─────
echo "  · fault-install"
fresh fault-install || exit 1
etc_listing "$C" > "$S/etc-before.txt"
run_act "$C" "$CO" "$S" "$S/act.log" ACT_TEST_FAULT=install
expect "fault-install: exit 4" exit_is 4 "$S/act.log"
expect "fault-install: quillfront is gone from /etc/nginx" test "$(qf_state "$C")" = "file:absent link:absent"
expect "fault-install: /etc/nginx is exactly as before the act" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
expect "fault-install: reloaded only because /etc/nginx is exactly as PRE read it" log_has "$S/act.log" 'reload: /etc/nginx is exactly as PRE read it'
echo "  · fault-install, then a rerun on the same host"
run_act "$C" "$CO" "$S" "$S/act-rerun.log"
expect "fault-install rerun: exit 0 (the rollback's reload left nothing pending)" exit_is 0 "$S/act-rerun.log"

# ── F-4: a co-tenant file changed after PRE, before the reload ──────────────
echo "  · etc-before"
fresh etc-before || exit 1
W_BEFORE="$(workers_of "$C")"
run_act "$C" "$CO" "$S" "$S/act.log" \
  ACT_TEST_HOOK_BEFORE_INSTALL="docker exec $C sh -c 'echo \"# a co-tenant edit, not reloaded\" >> /etc/nginx/sites-available/cotenant-test'"
expect "etc-before: exit 4 (rolled back)" exit_is 4 "$S/act.log"
expect "etc-before: the listing before the reload named the co-tenant's file" log_has "$S/act.log" 'cotenant-test: file 644 0:0'
expect "etc-before: NOT reloaded (it would have shipped the co-tenant's edit)" log_has "$S/act.log" 'NOT reloading: nginx never loaded quillfront'
expect "etc-before: no reload at all: the same nginx workers as before the act" test "$(workers_of "$C")" = "$W_BEFORE"
expect "etc-before: the co-tenant's edit is left in place" in_host "$C" 'tail -n 1 /etc/nginx/sites-available/cotenant-test | grep -q "not reloaded"'
expect "etc-before: quillfront is gone from /etc/nginx" test "$(qf_state "$C")" = "file:absent link:absent"

# ── F-4: a pending edit (a file changed after the workers started) ──────────
echo "  · pending-edit"
fresh pending-edit || exit 1
in_host "$C" 'echo "# pending, never reloaded" >> /etc/nginx/snippets/test-inert-a.conf'
etc_listing "$C" > "$S/etc-before.txt"
run_act "$C" "$CO" "$S" "$S/act.log"
expect "pending-edit: refused (exit 1)" exit_is 1 "$S/act.log"
expect "pending-edit: the freshness check named the file" log_has "$S/act.log" 'test-inert-a.conf (under /etc/nginx) changed at .*, after the running workers started'
expect "pending-edit: /etc/nginx is unchanged" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
expect "pending-edit: /var/www/quillmd-front was not created" test -z "$(in_host "$C" 'ls -A /var/www' | grep quillmd-front)"

# ── F-4: a snippet changed after the reload ─────────────────────────────────
echo "  · etc-after"
fresh etc-after || exit 1
run_act "$C" "$CO" "$S" "$S/act.log" \
  ACT_TEST_HOOK_AFTER_RELOAD="docker exec $C sh -c 'echo \"# changed after the reload\" >> /etc/nginx/snippets/test-inert-b.conf'"
expect "etc-after: exit 4 (POST's listing caught it, rolled back)" exit_is 4 "$S/act.log"
expect "etc-after: the POST listing named the snippet" log_has "$S/act.log" 'test-inert-b.conf: file 644 0:0'
expect "etc-after: quillfront is gone from /etc/nginx" test "$(qf_state "$C")" = "file:absent link:absent"
expect "etc-after: the snippet's change is left in place (not ours)" in_host "$C" 'grep -q "changed after the reload" /etc/nginx/snippets/test-inert-b.conf'

# ── the dry-run on a fresh host ─────────────────────────────────────────────
echo "  · dry-run"
fresh dry-run || exit 1
SNAP_BEFORE="$(etc_listing "$C"; in_host "$C" 'ls -la /var/www')"
run_act "$C" "$CO" "$S" "$S/act.log" --dry-run
expect "dry-run: exit 0" grep -q 'DRY-RUN END: 0 check(s) would have stopped the act; exit 0' "$S/act.log"
expect "dry-run: the host is unchanged" test "$(etc_listing "$C"; in_host "$C" 'ls -la /var/www')" = "$SNAP_BEFORE"
expect "dry-run: no receipts were written" test ! -e "$S/receipts"
expect "dry-run: it rendered quillfront from the live vhost" log_has "$S/act.log" 'equals front/quillmd/deploy/nginx/quillfront byte for byte'
expect "dry-run: it ran the freshness check (times read as this user)" log_has "$S/act.log" 'oldest of the master'

summary e2e
