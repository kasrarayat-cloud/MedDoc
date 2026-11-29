#!/usr/bin/env bash
# e2e-update.sh - the UPDATE act (act-update.sh), through a copy of the ruled-act door, against throwaway nginx
# containers laid out like the host (tests/lib.sh start_host) on which the FIRST act (act.sh) has installed
# quillfront and a release first, as on the live host. Nothing here reaches the live host: both acts run with
# ACT_MODE=test, every root step is one named container on the test host's own volumes and in its pid namespace,
# every probe goes to its published ports.
#   release 1    the first act installs a variant of the repository's site (the same inline script, so the same
#                CSP and the same quillfront; index.html and site.css differ by a comment)
#   happy        the update act ships the repository's site: exit 0; current -> releases/<its site-tree's 12 hex
#                digits>; releases/<release 1> kept and unchanged; quillfront, its link, the quillmd vhost and
#                every entry under /etc/nginx unchanged; the same nginx workers (no reload); the new bytes and the
#                same headers over HTTPS; the old paths still a 301 to "/"; the browser check
#   rerun        the same checkout again: refused (the release is already current), nothing changed
#   fault-swap   a fault right after the swap: exit 4, current back on release 1, served again; then a rerun of
#                the same checkout moves the earlier attempt's releases/<new> aside into attic/ and passes (exit 0)
#   real-content a file of the staged release altered after STAGE: POST catches the bytes, swapped back (exit 4)
#   header-moved somebody else adds a header to every answer right after the swap (an edit of quillfront and a reload):
#                POST's comparison with PRE's headers names it, swapped back (exit 4)
#   prev-changed somebody else removes a file of release 1 after the swap: POST's listing of it fails, the swap back
#                runs, and its own HTTP check finds that file not served: exit 5, MANUAL (not "swapped back")
#   drift        a checkout whose inline script changed (so its CSP and its quillfront): refused in PRE (exit 1),
#                nothing changed: that page needs a vhost act
#   another-prev a checkout whose declaration names another previous release (the live host's) than the one current
#                serves here: refused in PRE (exit 1), nothing changed
#   third-state  somebody else moves current after the swap: the swap back refuses to touch it (exit 5, MANUAL)
#   written      somebody else writes the checkout (site.js, index.html, root/lib.sh) once PRE has checked it: the
#                act ships and runs only its own copy of HEAD (exit 0, the declared bytes served, no line of the
#                writer's run)
#   operator-term  a TERM during the POST probe: the full rollback (exit 4), the previous release served again
#   rollback-term  TERM, HUP and INT while the swap back runs (slowed to 11 s, inside its 15 s bound): ignored,
#                the rollback completes
#   stage-term   a TERM during the stage step (slowed): exit 3, current untouched, the step's container gone
#   ceiling-post the door's own ceiling (60 s) during the POST probe: the fast rollback, RESULT inside 15 s
#   dry-run      on a host with release 1 installed: exit 0, the host unchanged, no receipts
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
echo "── the update act end to end, through the door, against throwaway hosts ($NGINX_IMAGE)"
command -v docker >/dev/null && command -v curl >/dev/null && command -v openssl >/dev/null || { no "docker, curl and openssl are needed"; exit 1; }
RUN="$(new_scratch e2e-update)"
SITE1="$RUN/site-r1"; cp -a "$SITE_SRC" "$SITE1" || { no "copy the site"; exit 1; }
printf '<!-- release 1 of the update test -->\n' >> "$SITE1/index.html"; printf '/* release 1 of the update test */\n' >> "$SITE1/site.css"
CO1="$RUN/checkout-r1"; CO2="$RUN/checkout-r2"
SITE_SRC="$SITE1" make_checkout "$CO1" || { no "make the first act's checkout (release 1)"; summary e2e-update; exit 1; }
# release 1 is named by the first act after its commit; the update's declaration must name it (PRE holds current to it)
PREV="$(git -C "$CO1" rev-parse --verify HEAD | cut -c1-12)"; TREE1="$(tree_of "$CO1")"
make_update_checkout "$CO2" "$SITE_SRC" "$PREV" "$TREE1" || { no "make the update act's checkout (the repository's site)"; summary e2e-update; exit 1; }
NEW="$(release_of "$CO2")"
QM="$(fsha "$DEPLOY_DIR/nginx/quillmd.baseline")"; QF="$(fsha "$CO2/front/quillmd/deploy/nginx/quillfront")"
INDEX1="$(fsha "$SITE1/index.html")"; INDEX2="$(fsha "$CO2/front/quillmd/site/index.html")"
CSP="$(sed -n "s/^csp  *//p" "$CO2/$UPDATE_DECL_REL" | head -n 1)"
echo "  release 1 releases/$PREV (index $INDEX1); the update releases/$NEW (index $INDEX2); quillfront $QF; RULED_ACT_MAX_SECS=$(update_budget_secs)"
expect "setup: the two releases differ, and both checkouts render the same quillfront" \
  test -n "$NEW" -a "$INDEX1" != "$INDEX2" -a "$QF" = "$(fsha "$CO1/front/quillmd/deploy/nginx/quillfront")"
expect "setup: the update's declaration names release 1 (releases/$PREV, site-tree ${TREE1:0:12}) as the previous release" \
  grep -qx "<!-- quillmd-front-previous: releases/$PREV site-tree=$TREE1 -->" "$CO2/$UPDATE_DECL_REL"
CONTAINERS=()
cleanup() { local c; for c in "${CONTAINERS[@]}"; do stop_host "$c"; done; }
trap cleanup EXIT
mkdir -p "$RUN/certs" && make_certs "$RUN/certs" || { no "test certificates"; exit 1; }

host_qm() { in_host "$1" "sha256sum < /etc/nginx/sites-available/quillmd | cut -d' ' -f1"; }
qf_state() { in_host "$1" 'if [ -f /etc/nginx/sites-available/quillfront ]; then printf "file:%s " "$(sha256sum < /etc/nginx/sites-available/quillfront | cut -d" " -f1)"; else printf "file:absent "; fi
  if [ -L /etc/nginx/sites-enabled/quillfront ]; then printf "link:%s" "$(readlink /etc/nginx/sites-enabled/quillfront)"; else printf "link:absent"; fi'; }
current_of() { in_host "$1" 'readlink /var/www/quillmd-front/current'; }
release_tree() { in_host "$1" "cd /var/www/quillmd-front/releases/$2 && find . | LC_ALL=C sort | while read -r p; do if [ -f \"\$p\" ]; then echo \"\$(stat -c '%a %u %g' \"\$p\") \$(sha256sum < \"\$p\" | cut -d' ' -f1) \$p\"; else echo \"\$(stat -c '%a %u %g' \"\$p\") - \$p\"; fi; done"; }
log_has() { grep -q -- "$2" "$1"; }
exit_is() { local want="$1" log="$2" got; got="$(sed -n 's/^.*RULED MUTATION — FINISHED at .*, exit \([0-9]*\)$/\1/p' "$log" | tail -n 1)"
  [ -z "$got" ] && got="$(sed -n 's/^.*RESULT: exit \([0-9]*\):.*/\1/p' "$log" | tail -n 1)"
  [ "$got" = "$want" ] || { echo "      (exit was '${got:-none}'; the log is $log)"; return 1; }; }
no_stale_budget() { ! grep -q 'BUDGET TABLE OUT OF DATE' "$1"; }
act_pid_of() { sed -n 's/^.*receipts: .*\/[0-9]*T[0-9]*Z-\([0-9]*\)-update$/\1/p' "$1" | head -n 1; }
no_step_containers() { [ -n "$1" ] && [ -z "$(docker ps -a --format '{{.Names}}' | grep -E -- "^qf-upd-[0-9t]+z-$1-" || true)" ]; }
workers_of() { in_host "$1" 'for d in /proc/[0-9]*; do s=$(cat $d/stat 2>/dev/null) || continue; r=${s##*) }; set -- $r; [ "$2" = 1 ] && echo ${d#/proc/}; done | sort | tr "\n" " "'; }
answer_of() {  # answer_of <container> <host> <path>: "<status> <location or -> via=<count of via headers>"
  local f; f="$(mktemp "$S/hdr-XXXXXX")"
  curl_host "$1" "$2" "$3" -D "$f" -o /dev/null
  printf '%s %s via=%s' "$(sed -n '1s/^HTTP\/[0-9.]* \([0-9]*\).*/\1/p' "$f")" \
    "$(sed -n 's/^[Ll]ocation: *//p' "$f" | tr -d '\r' | head -n 1 | grep . || echo -)" "$(grep -ci '^via:' "$f")"
}
index_of() { curl_host "$1" "$2" / -o "$S/b-index.html" && fsha "$S/b-index.html"; }
secs_of() { local t; t="$(grep -m1 -- "$2" "$1" | sed -n 's/^\([0-9][0-9]\):\([0-9][0-9]\):\([0-9][0-9]\)Z .*/\1 \2 \3/p')"; [ -n "$t" ] || { echo -1; return; }; set -- $t; echo $(( 10#$1 * 3600 + 10#$2 * 60 + 10#$3 )); }
no_process_of() {  # no process still runs with this checkout's helper, or the act's own copy of it, on its command line (/proc)
  local d c
  for d in /proc/[0-9]*; do
    c="$( { tr '\000' ' ' < "$d/cmdline"; } 2>/dev/null)" || continue
    case "$c" in *"$CO2/front/quillmd/deploy/frontdeploy.py"*|*"$S/receipts/"*"/checkout/front/quillmd/deploy/frontdeploy.py"*)
      echo "      still running: ${d#/proc/} ${c:0:120}"; return 1 ;; esac
  done
  return 0
}
# want <group>: QF_UPDATE_SCENARIOS (space-separated: happy fault-swap real-content written prev-changed drift signals)
# narrows the run
want() { [ -z "${QF_UPDATE_SCENARIOS:-}" ] || [[ " $QF_UPDATE_SCENARIOS " == *" $1 "* ]]; }
# install_first <tag>: a new host (C, S) with the first act run on it (release 1), as the live host is
install_first() {
  C="qf-e2eu-$1-$$"; S="$RUN/$1"; mkdir -p "$S"
  cp -a "$RUN/certs" "$S/certs" 2>/dev/null || true
  start_host "$C" "$S" || { no "$1: start the test host"; return 1; }
  CONTAINERS+=("$C")
  run_act "$C" "$CO1" "$S" "$S/act-first.log"
  if ! exit_is 0 "$S/act-first.log" >/dev/null || [ "$(current_of "$C")" != "releases/$PREV" ]; then no "$1: the first act installs release 1 (exit 0, current -> releases/$PREV)"; return 1; fi
  ok "$1: the first act installed quillfront and release 1 (current -> releases/$PREV)"
}
# run the update act directly (not through the door), in the background: for the signal scenarios
start_direct() {  # start_direct <log> [VAR=value ...] -> APID
  local log="$1"; shift
  local p80 p443 dc; p80="$(docker port "$C" 80/tcp | head -n 1 | sed 's/.*://')"; p443="$(docker port "$C" 443/tcp | head -n 1 | sed 's/.*://')"
  dc="$(git -C "$CO2" log -1 --format=%H -- "$UPDATE_DECL_REL")"
  ( cd "$CO2" && exec env ACT_MODE=test ACT_TEST_CONTAINER="$C" ACT_TEST_ADDR=127.0.0.1 ACT_TEST_PORTMAP="80=$p80,443=$p443" \
      ACT_TEST_CAFILE="$S/certs/ca.pem" ACT_TEST_CONF_DIR="$S/seed/sites" ACT_TEST_CONFD_DIR="$S/conf.d" ACT_RECEIPTS_DIR="$S/receipts" \
      RULED_ACT_MAX_SECS="$(update_budget_secs)" RULED_MUTATION_DECLARATION="$UPDATE_DECL_REL" RULED_MUTATION_DECL_COMMIT="$dc" \
      "$@" bash front/quillmd/deploy/act-update.sh "$CO2" ) > "$log" 2>&1 &
  APID=$!
}

# ── happy, then a rerun ──────────────────────────────────────────────────────
echo "  · happy"
if want happy && install_first happy; then
  etc_listing "$C" > "$S/etc-before.txt"; W_BEFORE="$(workers_of "$C")"; QFS_BEFORE="$(qf_state "$C")"
  release_tree "$C" "$PREV" > "$S/prev-before.txt"
  run_update_act "$C" "$CO2" "$S" "$S/act.log"
  expect "happy: the update act exits 0 through the door" exit_is 0 "$S/act.log"
  expect "happy: the door printed the declaration and its update manifest" log_has "$S/act.log" 'quillmd-front update manifest v1'
  expect "happy: current -> releases/$NEW (the release named by its site-tree)" test "$(current_of "$C")" = "releases/$NEW"
  expect "happy: releases/$PREV is kept, file for file unchanged" test "$(release_tree "$C" "$PREV")" = "$(cat "$S/prev-before.txt")"
  expect "happy: releases/$NEW is root-owned, dirs 755, files 644" \
    test "$(in_host "$C" "find /var/www/quillmd-front/releases/$NEW \( -type d ! -perm 755 \) -o \( -type f ! -perm 644 \) -o ! -user root | wc -l")" = 0
  expect "happy: quillfront's file and link are unchanged" test "$(qf_state "$C")" = "$QFS_BEFORE" -a "$QFS_BEFORE" = "file:$QF link:/etc/nginx/sites-available/quillfront"
  expect "happy: the quillmd vhost is untouched (QUILLMD_VHOST_AFTER)" test "$(host_qm "$C")" = "$QM"
  expect "happy: every file and link under /etc/nginx is exactly as before" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")"
  expect "happy: the same nginx workers as before the act (no reload)" test "$(workers_of "$C")" = "$W_BEFORE"
  expect "happy: https://quillmd.com/ is the new index.html, byte for byte" test "$(index_of "$C" quillmd.com)" = "$INDEX2"
  expect "happy: https://www.quillmd.com/ is the new index.html too" test "$(index_of "$C" www.quillmd.com)" = "$INDEX2"
  curl_host "$C" www.quillmd.com /site.js -D "$S/h-js.txt" -o "$S/b-js.js"
  expect "happy: https://www.quillmd.com/site.js is the new site.js" test "$(fsha "$S/b-js.js")" = "$(fsha "$CO2/front/quillmd/site/site.js")"
  curl_host "$C" quillmd.com / -D "$S/h-root.txt" -o /dev/null
  expect "happy: / carries the same CSP (the manifest's csp row)" grep -qiF "content-security-policy: $CSP" "$S/h-root.txt"
  for h in quillmd.com www.quillmd.com; do
    expect "happy: https://$h/privacy is still a 301 to / from nginx" test "$(answer_of "$C" "$h" /privacy)" = "301 / via=0"
  done
  expect "happy: PRE found release 1 served on both hosts" log_has "$S/act.log" 'UPDATE-PRE: [0-9]* of [0-9]* checks pass'
  expect "happy: PRE found current on the declared previous release (its name and site-tree)" log_has "$S/act.log" "releases/$PREV is the declared previous release (site-tree $TREE1)"
  expect "happy: from the snapshot on, the act read only its own copy of HEAD (git archive), never the checkout" \
    log_has "$S/act.log" 'from here the act reads only its copy of [0-9a-f]\{40\}'
  expect "happy: the result names the declaration and the commit that carries it" \
    bash -c "grep -qx 'declaration=$UPDATE_DECL_REL' '$S/receipts'/*-update/result.txt && grep -qx 'declaration_commit=$(git -C "$CO2" log -1 --format=%H -- "$UPDATE_DECL_REL")' '$S/receipts'/*-update/result.txt"
  expect "happy: POST passed every check" log_has "$S/act.log" 'UPDATE-POST: [0-9]* of [0-9]* checks pass'
  expect "happy: POST compared every answer's headers with PRE's" grep -q "🟢 every answer's headers as PRE recorded them" "$S/act.log"
  expect "happy: the act read the same workers (no reload) and /etc/nginx exactly as PRE" \
    bash -c "grep -q 'running workers as PRE: no reload' '$S/act.log' && grep -q '/etc/nginx exactly as PRE read it' '$S/act.log'"
  expect "happy: the previous release was listed again, unchanged" log_has "$S/act.log" 'the same release, file for file'
  expect "happy: the receipts hold the PRE and POST observations, the listings and the result" \
    bash -c "ls '$S/receipts'/*-update/pre.json '$S/receipts'/*-update/post.json '$S/receipts'/*-update/prev-listing.txt '$S/receipts'/*-update/etc-pre.txt '$S/receipts'/*-update/etc-post.txt '$S/receipts'/*-update/result.txt >/dev/null"
  expect "happy: every step was inside the budget table" no_stale_budget "$S/act.log"
  expect "happy: no step container is left" no_step_containers "$(act_pid_of "$S/act.log")"
  if [ -n "${QF_PLAYWRIGHT:-}" ] || node -e "require.resolve('playwright')" >/dev/null 2>&1; then
    P443="$(docker port "$C" 443/tcp | head -n 1 | sed 's/.*://')"
    timeout 180 node "$T_DIR/browser_csp.cjs" "$P443" "$S/browser.json" > "$S/browser.log" 2>&1
    BRC=$?
    sed 's/^/      /' "$S/browser.log" | tail -n 4
    expect "happy: in Chromium the new release runs under the same CSP with no refusal, no failed request, its fonts from /fonts/" test "$BRC" -eq 0
  else
    echo "  SKIP  the browser CSP check: no playwright module (set QF_PLAYWRIGHT=<path to the playwright package>)"
  fi
  echo "  · rerun"
  etc_listing "$C" > "$S/etc-before-rerun.txt"
  run_update_act "$C" "$CO2" "$S" "$S/act-rerun.log"
  expect "rerun: refused (exit 1)" exit_is 1 "$S/act-rerun.log"
  expect "rerun: refused because the release is already current" log_has "$S/act-rerun.log" 'is already current: nothing to do'
  expect "rerun: current, /etc/nginx unchanged" test "$(current_of "$C")" = "releases/$NEW" -a "$(etc_listing "$C")" = "$(cat "$S/etc-before-rerun.txt")"
fi

# ── a fault after the swap, then a rerun of the same checkout ───────────────
echo "  · fault-swap"
if want fault-swap && install_first fault-swap; then
  etc_listing "$C" > "$S/etc-before.txt"; W_BEFORE="$(workers_of "$C")"
  run_update_act "$C" "$CO2" "$S" "$S/act.log" ACT_TEST_FAULT=swap
  expect "fault-swap: exit 4 (swapped back)" exit_is 4 "$S/act.log"
  expect "fault-swap: current -> releases/$PREV again" test "$(current_of "$C")" = "releases/$PREV"
  expect "fault-swap: https://quillmd.com/ serves release 1 again" test "$(index_of "$C" quillmd.com)" = "$INDEX1"
  expect "fault-swap: the rollback's own HTTP check passed" log_has "$S/act.log" 'UPDATE-ROLLBACK: [0-9]* of [0-9]* checks pass'
  expect "fault-swap: releases/$NEW stays (inert: nothing serves it)" in_host "$C" "test -d /var/www/quillmd-front/releases/$NEW"
  expect "fault-swap: /etc/nginx exactly as before, the same workers" test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")" -a "$(workers_of "$C")" = "$W_BEFORE"
  echo "  · fault-swap, then a rerun of the same checkout"
  run_update_act "$C" "$CO2" "$S" "$S/act-rerun.log"
  expect "fault-swap rerun: exit 0" exit_is 0 "$S/act-rerun.log"
  expect "fault-swap rerun: the earlier attempt's releases/$NEW was moved aside into attic/<UTC>-update/" \
    log_has "$S/act-rerun.log" "MOVED-ASIDE releases/$NEW -> attic/.*-update/$NEW"
  expect "fault-swap rerun: that directory is kept in the attic" in_host "$C" "test -d /var/www/quillmd-front/attic/*-update/$NEW"
  expect "fault-swap rerun: current -> releases/$NEW, the new page served" test "$(current_of "$C")" = "releases/$NEW" -a "$(index_of "$C" quillmd.com)" = "$INDEX2"
fi

# ── a real content fault ─────────────────────────────────────────────────────
echo "  · real-content"
if want real-content && install_first real-content; then
  run_update_act "$C" "$CO2" "$S" "$S/act.log" \
    ACT_TEST_HOOK_AFTER_STAGE="docker exec $C sh -c 'printf x >> /var/www/quillmd-front/releases/$NEW/site.js'"
  expect "real-content: exit 4 (POST caught it, swapped back)" exit_is 4 "$S/act.log"
  expect "real-content: POST named the body" log_has "$S/act.log" 'body sha256'
  expect "real-content: current -> releases/$PREV, release 1 served" test "$(current_of "$C")" = "releases/$PREV" -a "$(index_of "$C" quillmd.com)" = "$INDEX1"
  echo "  · header-moved: somebody else adds a header to every answer (an edit of quillfront and a reload) right after the swap"
  run_update_act "$C" "$CO2" "$S" "$S/act-header.log" \
    ACT_TEST_HOOK_AFTER_SWAP="docker exec $C sh -c 'sed -i \"s|add_header X-Frame-Options \\\"SAMEORIGIN\\\" always;|add_header X-Frame-Options \\\"SAMEORIGIN\\\" always; add_header X-Test-Added \\\"1\\\" always;|\" /etc/nginx/sites-available/quillfront && nginx -s reload && sleep 2'"
  expect "header-moved: exit 4 (swapped back)" exit_is 4 "$S/act-header.log"
  expect "header-moved: POST's comparison with PRE's headers named the new header" \
    bash -c "grep -q \"🔴 every answer's headers as PRE recorded them\" '$S/act-header.log' && grep -q 'x-test-added' '$S/act-header.log'"
  expect "header-moved: current -> releases/$PREV" test "$(current_of "$C")" = "releases/$PREV"
fi

# ── somebody else writes the checkout while the act runs ───────────────────
echo "  · written: site.js, index.html and root/lib.sh rewritten in the checkout once PRE has checked the manifest"
if want written && install_first written; then
  CO5="$RUN/checkout-r5"; make_update_checkout "$CO5" "$SITE_SRC" "$PREV" "$TREE1" || no "written: make its checkout"
  JS_DECLARED="$(fsha "$CO5/front/quillmd/site/site.js")"
  ( for i in $(seq 1 1200); do grep -q -- '── pre / cpt-pin' "$S/act-written.log" 2>/dev/null && break; sleep 0.1; done
    printf '\nwindow.__qfUndeclared = "written after PRE checked the manifest";\n' >> "$CO5/front/quillmd/site/site.js"
    sed -i 's|<title>[^<]*</title>|<title>UNDECLARED TITLE</title>|' "$CO5/front/quillmd/site/index.html"
    # on the test host's /var/www volume, which its root steps (--volumes-from) and read-only steps both see
    printf '%s\n' 'touch /var/www/qf-undeclared-lib-line-ran 2>/dev/null' >> "$CO5/front/quillmd/deploy/root/lib.sh"
    echo "written at $(date -u +%H:%M:%SZ)" ) > "$S/writer.log" 2>&1 &
  WPID=$!
  # PRE's probe waits 3 s first (test mode), so the writer, which sees the door's log up to a second late, writes
  # while the act is still in PRE, before STAGE packs the site
  run_update_act "$C" "$CO5" "$S" "$S/act-written.log" ACT_TEST_PROBE_DELAY_UPDATE_PRE=3
  wait "$WPID"
  expect "written: the writer did rewrite the checkout (after PRE's manifest check)" \
    bash -c "grep -q '^written at' '$S/writer.log' && grep -q __qfUndeclared '$CO5/front/quillmd/site/site.js' && grep -q 'UNDECLARED TITLE' '$CO5/front/quillmd/site/index.html'"
  T_W="$(sed -n 's/^written at \([0-9][0-9]\):\([0-9][0-9]\):\([0-9][0-9]\)Z$/\1 \2 \3/p' "$S/writer.log")"
  T_W="$( [ -n "$T_W" ] && set -- $T_W && echo $(( 10#$1 * 3600 + 10#$2 * 60 + 10#$3 )) || echo -1)"
  T_ST="$(secs_of "$S/act-written.log" '── stage / copy')"
  expect "written: the writer wrote no later than the act's STAGE began (${T_W}s, ${T_ST}s): the test is not vacuous" \
    test "$T_W" -ge 0 -a "$T_ST" -ge 0 -a "$T_W" -le "$T_ST"
  expect "written: the act still exits 0" exit_is 0 "$S/act-written.log"
  expect "written: https://quillmd.com/ is the declared index.html, not the rewritten one" test "$(index_of "$C" quillmd.com)" = "$INDEX2"
  curl_host "$C" www.quillmd.com /site.js -o "$S/b-js-written.js"
  expect "written: https://www.quillmd.com/site.js is the declared site.js, not the rewritten one" test "$(fsha "$S/b-js-written.js")" = "$JS_DECLARED"
  expect "written: no root or read-only step ran the line appended to root/lib.sh" in_host "$C" 'test ! -e /var/www/qf-undeclared-lib-line-ran'
  expect "written: check-decl now refuses that checkout (so the bytes served are the declared ones, not the checkout's)" \
    not bash -c "cd '$CO5' && python3 -I -B front/quillmd/deploy/frontdeploy.py check-decl --repo . --kind update --declaration '$UPDATE_DECL_REL' >/dev/null"
fi

# ── the previous release changed under the act: the swap back cannot be confirmed ──
echo "  · prev-changed: somebody else removes release 1's site.js right after the swap"
if want prev-changed && install_first prev-changed; then
  run_update_act "$C" "$CO2" "$S" "$S/act-prev.log" \
    ACT_TEST_HOOK_AFTER_SWAP="docker exec $C sh -c 'rm /var/www/quillmd-front/releases/$PREV/site.js'"
  expect "prev-changed: POST found release 1 changed (listed again)" log_has "$S/act-prev.log" "releases/$PREV changed during the act"
  expect "prev-changed: the swap back's own HTTP check found site.js not served: exit 5 (MANUAL), not 4" exit_is 5 "$S/act-prev.log"
  expect "prev-changed: the manual commands were printed" log_has "$S/act-prev.log" 'MANUAL ACTION'
  expect "prev-changed: the rollback's check named the missing file on both hosts" \
    bash -c "grep -q '🔴 https://quillmd.com/site.js' '$S/act-prev.log' && grep -q '🔴 https://www.quillmd.com/site.js' '$S/act-prev.log'"
  expect "prev-changed: current was swapped back (releases/$PREV), the state the manual text reads first" test "$(current_of "$C")" = "releases/$PREV"
fi

# ── drift: a page whose CSP moved; then a third party during the rollback ───
echo "  · drift"
if want drift && install_first drift; then
  SITE3="$RUN/site-r3"; cp -a "$SITE_SRC" "$SITE3"
  python3 -I - "$SITE3/index.html" <<'PY' || no "drift: change the inline script"
import sys
p = sys.argv[1]; t = open(p, encoding='utf-8').read()
a = "  if (intro) setTimeout(function () { d.classList.remove('is-intro'); }, 7000);\n"
assert t.count(a) == 1, 'the inline script anchor'
open(p, 'w', encoding='utf-8').write(t.replace(a, a + "  /* a changed inline script: a new CSP hash */\n", 1))
PY
  CO3="$RUN/checkout-r3"; make_update_checkout "$CO3" "$SITE3" "$PREV" "$TREE1" || no "drift: make its checkout"
  expect "drift: that checkout's quillfront (a new CSP) is not the installed one" test "$(fsha "$CO3/front/quillmd/deploy/nginx/quillfront")" != "$QF"
  etc_listing "$C" > "$S/etc-before.txt"; T_BEFORE="$(in_host "$C" 'ls -la /var/www/quillmd-front /var/www/quillmd-front/releases')"
  run_update_act "$C" "$CO3" "$S" "$S/act-drift.log"
  expect "drift: refused in PRE (exit 1)" exit_is 1 "$S/act-drift.log"
  expect "drift: refused because the installed quillfront is not the checkout's (a vhost act)" log_has "$S/act-drift.log" "is not the checkout's quillfront"
  expect "drift: nothing changed (/etc/nginx, /var/www/quillmd-front)" \
    test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")" -a "$(in_host "$C" 'ls -la /var/www/quillmd-front /var/www/quillmd-front/releases')" = "$T_BEFORE"
  echo "  · another-prev: a declaration naming another previous release (the live host's) than the one current serves here"
  CO4="$RUN/checkout-r4"; make_update_checkout "$CO4" || no "another-prev: make its checkout"
  expect "another-prev: that declaration does not name release 1" not grep -q "releases/$PREV site-tree=" "$CO4/$UPDATE_DECL_REL"
  run_update_act "$C" "$CO4" "$S" "$S/act-another.log"
  expect "another-prev: refused in PRE (exit 1)" exit_is 1 "$S/act-another.log"
  expect "another-prev: refused because current is not the declared previous release" log_has "$S/act-another.log" 'not the declared host'
  expect "another-prev: nothing changed (/etc/nginx, /var/www/quillmd-front: no new release staged, current as it was)" \
    test "$(etc_listing "$C")" = "$(cat "$S/etc-before.txt")" -a "$(in_host "$C" 'ls -la /var/www/quillmd-front /var/www/quillmd-front/releases')" = "$T_BEFORE"
  echo "  · third-state"
  run_update_act "$C" "$CO2" "$S" "$S/act-third.log" ACT_TEST_FAULT=post \
    ACT_TEST_HOOK_BEFORE_ROLLBACK="docker exec $C sh -c 'mkdir -p /var/www/quillmd-front/releases/abcabcabcabc && ln -s releases/abcabcabcabc /var/www/quillmd-front/.current-test && mv -T /var/www/quillmd-front/.current-test /var/www/quillmd-front/current'"
  expect "third-state: exit 5 (manual action)" exit_is 5 "$S/act-third.log"
  expect "third-state: the swap back refused the third state and touched nothing" log_has "$S/act-third.log" 'current-in-a-third-state releases/abcabcabcabc'
  expect "third-state: current is left as the third party set it" test "$(current_of "$C")" = "releases/abcabcabcabc"
  expect "third-state: the manual commands were printed" log_has "$S/act-third.log" 'MANUAL ACTION'
fi

# ── signals ──────────────────────────────────────────────────────────────────
echo "  · operator-term: a TERM during the POST probe"
if want signals && install_first signals; then
  start_direct "$S/act-term.log" ACT_TEST_PROBE_DELAY_UPDATE_POST=600
  for i in $(seq 1 240); do grep -q '── post / http' "$S/act-term.log" && break; sleep 1; done
  sleep 3
  kill -TERM "$APID"
  for i in $(seq 1 240); do kill -0 "$APID" 2>/dev/null || break; sleep 1; done
  wait "$APID"; ARC=$?
  expect "operator-term: the act exited 4" test "$ARC" -eq 4
  expect "operator-term: it took the signal during post / http" log_has "$S/act-term.log" 'signal TERM during post / http'
  expect "operator-term: far from the ceiling: the full rollback, not the fast one" not log_has "$S/act-term.log" 'the fast rollback'
  expect "operator-term: the rollback's HTTP checks passed" log_has "$S/act-term.log" 'UPDATE-ROLLBACK: [0-9]* of [0-9]* checks pass'
  expect "operator-term: current -> releases/$PREV, release 1 served" test "$(current_of "$C")" = "releases/$PREV" -a "$(index_of "$C" quillmd.com)" = "$INDEX1"
  expect "operator-term: the act ran its helper from its own copy of HEAD (so the check below looks at the right command line)" \
    log_has "$S/act-term.log" "from here the act reads only its copy of [0-9a-f]\{40\} ($S/receipts/"
  expect "operator-term: no process of the stopped step is left" no_process_of
  echo "  · rollback-term: TERM, HUP and INT while the swap back runs (slowed to 11 s, inside its 15 s bound)"
  start_direct "$S/act-rbterm.log" ACT_TEST_FAULT=post ACT_TEST_SLOW_STEP=swap-back ACT_TEST_SLOW_SECS=11
  for i in $(seq 1 240); do grep -q '── rollback / swap-back' "$S/act-rbterm.log" && break; sleep 1; done
  sleep 4
  kill -TERM "$APID"; sleep 1; kill -HUP "$APID"; sleep 1; kill -INT "$APID"; sleep 2
  ALIVE=no; kill -0 "$APID" 2>/dev/null && ALIVE=yes
  for i in $(seq 1 240); do kill -0 "$APID" 2>/dev/null || break; sleep 1; done
  wait "$APID"; ARC=$?
  expect "rollback-term: the act was still running 2 s after the three signals (ignored)" test "$ALIVE" = yes
  expect "rollback-term: the act exited 4, no MANUAL ACTION, no signal handled in the rollback" \
    bash -c "[ '$ARC' -eq 4 ] && ! grep -q 'MANUAL ACTION' '$S/act-rbterm.log' && ! grep -q 'signal [A-Z]* during' '$S/act-rbterm.log'"
  expect "rollback-term: the rollback ran to its end (its HTTP checks passed)" log_has "$S/act-rbterm.log" 'UPDATE-ROLLBACK: [0-9]* of [0-9]* checks pass'
  expect "rollback-term: current -> releases/$PREV" test "$(current_of "$C")" = "releases/$PREV"
  echo "  · stage-term: a TERM during the stage step"
  start_direct "$S/act-stterm.log" ACT_TEST_SLOW_STEP=stage ACT_TEST_SLOW_SECS=60
  for i in $(seq 1 240); do grep -q '── stage / copy' "$S/act-stterm.log" && break; sleep 1; done
  sleep 4
  kill -TERM "$APID"
  for i in $(seq 1 120); do kill -0 "$APID" 2>/dev/null || break; sleep 1; done
  wait "$APID"; ARC=$?
  expect "stage-term: exit 3 (stopped before the swap)" test "$ARC" -eq 3
  expect "stage-term: the slow stage step's container was stopped and confirmed gone" log_has "$S/act-stterm.log" 'its container qf-upd-.*-stage is gone'
  expect "stage-term: current untouched (releases/$PREV)" test "$(current_of "$C")" = "releases/$PREV"
  echo "  · ceiling-post: the door's ceiling during the POST probe"
  QF_MAX_SECS=60 run_update_act "$C" "$CO2" "$S" "$S/act-ceiling.log" ACT_TEST_IGNORE_BUDGET=1 ACT_TEST_PROBE_DELAY_UPDATE_POST=600
  expect "ceiling-post: the door's ceiling fired" log_has "$S/act-ceiling.log" 'WALL-CLOCK CEILING 60s REACHED'
  expect "ceiling-post: the act took the signal during post / http and chose the fast rollback" \
    bash -c "grep -q 'signal TERM during post / http' '$S/act-ceiling.log' && grep -q 'the fast rollback' '$S/act-ceiling.log'"
  T_SIG="$(secs_of "$S/act-ceiling.log" 'signal TERM during')"; T_RES="$(secs_of "$S/act-ceiling.log" 'RESULT: exit 4')"
  expect "ceiling-post: RESULT exit 4 came $(( T_RES - T_SIG ))s after the signal, inside the door's 15 s grace" \
    test "$T_SIG" -ge 0 -a "$T_RES" -ge "$T_SIG" -a $(( T_RES - T_SIG )) -lt 15
  expect "ceiling-post: the door's sentinel was printed" log_has "$S/act-ceiling.log" '__RULED_ACT_COMPLETE__'
  expect "ceiling-post: current -> releases/$PREV, release 1 served" test "$(current_of "$C")" = "releases/$PREV" -a "$(index_of "$C" quillmd.com)" = "$INDEX1"
  expect "ceiling-post: no step container of this act is left" no_step_containers "$(act_pid_of "$S/act-ceiling.log")"
  echo "  · dry-run"
  SNAP_BEFORE="$(etc_listing "$C"; in_host "$C" 'ls -laR /var/www/quillmd-front')"
  run_update_act "$C" "$CO2" "$S" "$S/act-dry.log" --dry-run ACT_RECEIPTS_DIR="$S/receipts-dry"
  expect "dry-run: exit 0" grep -q 'DRY-RUN END: 0 check(s) would have stopped the act; exit 0' "$S/act-dry.log"
  expect "dry-run: the host is unchanged" test "$(etc_listing "$C"; in_host "$C" 'ls -laR /var/www/quillmd-front')" = "$SNAP_BEFORE"
  expect "dry-run: no receipts were written" test ! -e "$S/receipts-dry"
  expect "dry-run: it found release 1 served (UPDATE-PRE)" log_has "$S/act-dry.log" 'UPDATE-PRE: [0-9]* of [0-9]* checks pass'
  expect "dry-run: it printed every step through POST" log_has "$S/act-dry.log" '── post / etc'
fi
summary e2e-update
