#!/usr/bin/env bash
# The packages of a CPT Studio image, and which of them wait for an update.
#
#   list <image>  prints them: a first line that names the image, its revision and how many of each kind follow and
#                 then, sorted, "deb <package> <version>" and "py <name>==<version>". docs/foundation/live-packages.txt
#                 is this text of the image that serves.
#   check <list>  asks Debian's security archive and PyPI about such a text. Exit 0: nothing waits. Exit 1: something
#                 does, each named with what is installed and what mends it.
#
# Exit 2, in both: it cannot be told. .github/workflows/cpt-studio-scan.yml asks every week; cpt-studio/ops/INSTALL.md
# ("The image's Debian packages and its Python") says what to do then.
#
# A question that nobody answered looks like one with nothing waiting. So the last entry of each question is one that is
# not in the image and certainly old, and an answer that does not name it is no answer.
set -Eeuo pipefail
trap 'exit 2' ERR  # whatever else goes wrong: never 0 or 1
export LC_ALL=C
gate=$(dirname "${BASH_SOURCE[0]}")/verify-cpt-studio.sh
python=${CPT_STUDIO_CI_PYTHON:-python3}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
said=$work/said  # what the last command wrote beside its answer: shown when that is no answer
: >"$said"
cannot() {
  cat "$said" >&2
  echo "Cannot tell: $1." >&2
  exit 2
}

formed() {  # <list> <its name in a message>: whole, and of Debian 12, the one Debian that is asked
  local odd held
  head -n 1 "$1" 2>"$said" | grep -qE '^# [^ ]+ revision [0-9a-f]{40} sha256:[0-9a-f]{64} [0-9]+ deb [0-9]+ py$' \
    || cannot "the first line of $2 does not name an image, its revision and how many packages follow"
  odd=$(tail -n +2 "$1" | grep -vE \
    '^(deb [a-z0-9][a-z0-9.+-]+ [0-9][A-Za-z0-9.+~:-]*|py [A-Za-z0-9][A-Za-z0-9._-]*==[0-9][A-Za-z0-9.+!-]*)$') \
    && cannot "a line of $2 is no package and its version: ${odd%%$'\n'*}"
  grep -q '^deb base-files 12\.' "$1" || cannot "$2 is not of an image of Debian 12"
  grep -q '^py ' "$1" || cannot "$2 names no Python package"
  held="$(grep -c '^deb ' "$1") deb $(grep -c '^py ' "$1") py"
  [[ "$(head -n 1 "$1")" == *" $held" ]] || cannot "$2 is not whole: it holds $held, and its first line says otherwise"
}

list() {  # <image>: read in containers with no network, no secret and nothing mounted
  local image=$1 named
  local inside=(docker run --rm --pull=never --network none --read-only --cap-drop ALL
    --security-opt no-new-privileges --no-healthcheck --entrypoint)
  named=$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}} {{.Id}}' \
    "$image" 2>"$said") || cannot "there is no image $image here"
  "${inside[@]}" dpkg-query "$image" -W -f '${db:Status-Status} deb ${Package} ${Version}\n' >"$work/deb" 2>"$said" \
    || cannot "the Debian packages of $image cannot be read"
  "${inside[@]}" python "$image" -I -c \
    'import importlib.metadata as m; [print(f"py {d.name}=={d.version}") for d in m.distributions()]' \
    >"$work/py" 2>"$said" || cannot "the Python packages of $image cannot be read"
  sed -n 's/^installed //p' "$work/deb" | sort -u - "$work/py" >"$work/packages"
  echo "# $image revision $named $(grep -c '^deb ' "$work/packages") deb $(grep -c '^py ' "$work/packages") py" \
    | cat - "$work/packages" >"$work/list"
  formed "$work/list" "the list of $image"
  cat "$work/list"
}

check() {  # <list>
  local names package installed fixed exceptions odd
  formed "$1" "$1"

  # --error-on=any: apt-get update otherwise ends well though it fetched nothing.
  { sed -n 's/^deb //p' "$1"; echo 'openssl 0'; } >"$work/deb"
  mapfile -t names < <(cut -d ' ' -f 1 "$work/deb")
  docker run --rm debian:bookworm-slim sh -euc 'apt-get update -qq --error-on=any >&2; apt-cache madison "$@"' sh \
    "${names[@]}" >"$work/archive" 2>"$said" || cannot "Debian's archive did not answer"
  while read -r package installed; do
    fixed=$(awk -v package="$package" \
      '$1 == package && $6 == "bookworm-security/main" && !found++ { print $3 }' "$work/archive")
    if [[ -n "$fixed" ]] && ! dpkg --compare-versions "$installed" ge "$fixed"; then
      echo "deb $package $installed -> $fixed"
    fi
  done <"$work/deb" >"$work/waiting"
  grep -q '^deb openssl 0 -> ' "$work/waiting" \
    || cannot "Debian's answer does not name openssl 0, asked last and certainly old"
  odd=$(cut -d ' ' -f 1 "$work/deb" | grep -vxFf <(awk '{ print $1 }' "$work/archive")) \
    && cannot "Debian's archive knows no package ${odd//$'\n'/, }"

  # The exceptions are the gate's: read from its one audit line, never written here. pip_audit ends with 1 for an
  # advisory and for an error alike, so its table is read and not its exit code; --strict, because it otherwise passes
  # over a package that PyPI does not know; a cache of this run alone, because it otherwise repeats what PyPI said up to
  # 15 minutes ago, of the control as well.
  { sed -n 's/^py //p' "$1"; echo 'jinja2==2.4.1'; } >"$work/py"
  mapfile -t exceptions < <(grep -e '-m pip_audit' "$gate" | grep -oE -e '--ignore-vuln[ =][^ ]+' | tr ' ' =)
  "$python" -m pip_audit --strict --no-deps --disable-pip --cache-dir "$work/cache" --progress-spinner off --desc off \
    "${exceptions[@]}" -r "$work/py" >"$work/pypi" 2>"$said" || true
  grep -qE '^jinja2 +2\.4\.1 ' "$work/pypi" \
    || cannot "PyPI's answer does not name jinja2 2.4.1, asked last and certainly old"
  awk 'NR > 2 && ($1 " " $2) != "jinja2 2.4.1" \
    { print "py", $1, $2, "->", ($4 ? $4 : "no version yet"), "(" $3 ")" }' "$work/pypi" | sort -u >>"$work/waiting"

  sed -i '/^deb openssl 0 -> /d' "$work/waiting"
  head -n 1 "$1"
  echo "Asked about $(grep -c '^deb ' "$1") packages of Debian and $(grep -c '^py ' "$1") of Python."
  if [[ -s "$work/waiting" ]]; then
    cat "$work/waiting"
    echo "These wait. How a release takes them: cpt-studio/ops/INSTALL.md, The image's Debian packages and its Python."
    exit 1
  fi
  echo 'Nothing waits.'
}

case "$#:${1-}" in
  2:list) list "$2" ;;
  2:check) check "$2" ;;
  *) cannot 'use "cpt-studio-packages.sh list <image>" or "cpt-studio-packages.sh check <list>"' ;;
esac
