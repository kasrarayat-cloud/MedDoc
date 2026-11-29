#!/usr/bin/env bash
# run-all.sh - every test of the QuillMD front page acts (act.sh, the first; act-update.sh, a new release); none of
# them changes the live host. From the repository root:
#   bash front/quillmd/deploy/tests/run-all.sh                  # everything
#   QF_SKIP_HOST=1 bash front/quillmd/deploy/tests/run-all.sh   # off the host (CI): no live-set
#                                                               # routing test, no dry-runs
# Needs: python3, docker (nginx:1.24.0-alpine, alpine:3 and alpine/curl present locally), openssl,
# curl; node with playwright for the browser check (QF_PLAYWRIGHT=<path to the package>).
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SRC="${QF_SRC_ROOT:-$(cd "$D/../../../.." && pwd -P)}"
rc=0
echo "════ unit (frontdeploy.py)"
python3 -I -B "$D/test_frontdeploy.py" || rc=1
echo "════ the staged update declaration's manifest equals the staged tree"
python3 -I -B "$D/../frontdeploy.py" check-decl --repo "$SRC" --kind update --declaration "$SRC/docs/foundation/mutations/20261129-quillmd-front-page-update-1.md" || rc=1
echo "   (the first act's declaration, 20261129-quillmd-front-page.md, is the record of the release it installed at"
echo "    2026-11-29 10:23Z, releases/747e0b86cd89, and is kept as it was: its manifest pins that release's bytes)"
echo "════ nginx routing, the fixture set"
bash "$D/nginx-routing.sh" || rc=1
echo "════ end to end, the first act"
bash "$D/e2e.sh" || rc=1
echo "════ end to end, the update act (after the first act, on throwaway hosts)"
bash "$D/e2e-update.sh" || rc=1
echo "════ signals (F-2), the first act"
bash "$D/signals.sh" || rc=1
echo "════ the production root route against a scratch root (F-5; the update act's root steps too)"
bash "$D/route-chroot.sh" || rc=1
if [ -z "${QF_SKIP_HOST:-}" ]; then
  echo "════ nginx routing, THE LIVE SET (read-only mounts, dummy certificates)"
  bash "$D/nginx-routing.sh" --live || rc=1
  echo "════ dry-runs on this host (the first act refuses; the update act passes)"
  bash "$D/dry-run.sh" || rc=1
fi
echo "════ $( [ "$rc" -eq 0 ] && echo 'ALL PASSED' || echo 'SOMETHING FAILED (above)')"
exit "$rc"
