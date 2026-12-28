#!/usr/bin/env bash
# The packages of an image on the site's host, and which of them wait for an update.
#
#   list <image>  prints them: a first line that names the image, its revision and how many of each kind follow and
#                 then, sorted, "deb <package> <version>" and "py <name>==<version>". docs/foundation/live-packages.txt
#                 is this text of the image that serves.
#   check <list>  asks Debian's security archive and PyPI about such a text. Exit 0: nothing waits. Exit 1: something
#                 does, each named with what is installed and what mends it.
#
# Two images are made by others, and cpt-studio/ops/install.py pins them; <image> is then the tag and the digest that
# are pinned (<name>:<tag>@sha256:...), and the first line has them and no revision. HELPER_IMAGE
# (docs/foundation/helper-packages.txt) is of Debian and Python too. POSTGRES_IMAGE (docs/foundation/db-packages.txt)
# has "apk <package> <version> <its source package>" and "postgresql <version>", about which Alpine's security database
# and PostgreSQL's list of its releases are asked. What waits in these two can be taken only once their maker has built
# it in. So exit 1 also needs something to take: a newer minor version of PostgreSQL, a major that is mended no more, or
# a newer build under the tag. Without one what waits is named, and the exit is 0.
#
# Exit 2, in both: it cannot be told. .github/workflows/cpt-studio-scan.yml asks every week; cpt-studio/ops/INSTALL.md
# ("The image's Debian packages and its Python", "The database's image and the helper's") says what to do then.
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

held() {  # <list>: how many packages it holds, in the words of a first line
  if grep -qE '^(apk|postgresql) ' "$1"; then
    echo "$(grep -c '^apk ' "$1") apk"
  else
    echo "$(grep -c '^deb ' "$1") deb $(grep -c '^py ' "$1") py"
  fi
}

formed() {  # <list> <its name in a message>: whole, and of the `system` that is asked about its image
  local odd line pin='[^ :@]+:[^ :@]+@sha256:[0-9a-f]{64}'
  line='deb [a-z0-9][a-z0-9.+-]+ [0-9][A-Za-z0-9.+~:-]*|py [A-Za-z0-9][A-Za-z0-9._-]*==[0-9][A-Za-z0-9.+!-]*'
  head -n 1 "$1" 2>"$said" | grep -qE \
    "^# ([^ ]+ revision [0-9a-f]{40}|$pin) sha256:[0-9a-f]{64} ([0-9]+ deb [0-9]+ py|[0-9]+ apk)\$" \
    || cannot "the first line of $2 does not name an image, its revision and how many packages follow"
  case $(head -n 1 "$1") in
    *' revision '*) system='Debian 12' ;;
    *' py') system='Debian 13' ;;
    *)
      system=Alpine
      line='apk [a-z0-9][a-z0-9.+_-]+ [0-9][a-z0-9._]*-r[0-9]+ [a-z0-9][a-z0-9.+_-]+|postgresql [0-9]+\.[0-9]+'
      ;;
  esac
  odd=$(tail -n +2 "$1" | grep -vE "^($line)\$") \
    && cannot "a line of $2 is no package and its version: ${odd%%$'\n'*}"
  if [[ "$system" == Alpine ]]; then
    grep -q '^apk alpine-release [0-9]*\.[0-9]*\.' "$1" || cannot "$2 is not of an image of Alpine"
    [[ $(grep -c '^postgresql ' "$1") == 1 ]] || cannot "$2 does not name one version of PostgreSQL"
  else
    grep -q "^deb base-files ${system#Debian }\." "$1" || cannot "$2 is not of an image of $system"
    grep -q '^py ' "$1" || cannot "$2 names no Python package"
  fi
  [[ "$(head -n 1 "$1")" == *" $(held "$1")" ]] \
    || cannot "$2 is not whole: it holds $(held "$1"), and its first line says otherwise"
}

list() {  # <image>: read in containers with no network, no secret and nothing mounted
  local image=$1 named="$1 revision"
  local inside=(docker run --rm --pull=never --network none --read-only --cap-drop ALL
    --security-opt no-new-privileges --no-healthcheck --entrypoint)
  local id='{{index .Config.Labels "org.opencontainers.image.revision"}} {{.Id}}'
  if [[ "$image" == *sha256:* ]]; then named=$image id='{{.Id}}'; fi  # another's image, named by its pin
  named+=" $(docker image inspect --format "$id" "$image" 2>"$said")" || cannot "there is no image $image here"
  if [[ "$image" == postgres:* ]]; then
    "${inside[@]}" cat "$image" /lib/apk/db/installed >"$work/apk" 2>"$said" \
      || cannot "the Alpine packages of $image cannot be read"
    "${inside[@]}" postgres "$image" --version >"$work/server" 2>"$said" \
      || cannot "$image does not say which PostgreSQL it holds"
    # An empty line ends a package. A name with a dot before it is a bundle made in the image, no package of Alpine's.
    awk -F: '{ of[$1] = $2 } !NF { if (of["P"] !~ /^\./) print "apk", of["P"], of["V"], of["o"]; delete of }' \
      "$work/apk" | sort -u - <(sed 's/^postgres (PostgreSQL) /postgresql /' "$work/server") >"$work/packages"
  else
    "${inside[@]}" dpkg-query "$image" -W -f '${db:Status-Status} deb ${Package} ${Version}\n' >"$work/deb" 2>"$said" \
      || cannot "the Debian packages of $image cannot be read"
    "${inside[@]}" python "$image" -I -c \
      'import importlib.metadata as m; [print(f"py {d.name}=={d.version}") for d in m.distributions()]' \
      >"$work/py" 2>"$said" || cannot "the Python packages of $image cannot be read"
    sed -n 's/^installed //p' "$work/deb" | sort -u - "$work/py" >"$work/packages"
  fi
  echo "# $named $(held "$work/packages")" | cat - "$work/packages" >"$work/list"
  formed "$work/list" "the list of $image"
  cat "$work/list"
}

debian_and_pypi() {  # <list>
  local names package installed fixed exceptions odd suite=bookworm
  if [[ "$system" == 'Debian 13' ]]; then suite=trixie; fi

  # --error-on=any: apt-get update otherwise ends well though it fetched nothing.
  { sed -n 's/^deb //p' "$1"; echo 'openssl 0'; } >"$work/deb"
  mapfile -t names < <(cut -d ' ' -f 1 "$work/deb")
  docker run --rm "debian:$suite-slim" sh -euc 'apt-get update -qq --error-on=any >&2; apt-cache madison "$@"' sh \
    "${names[@]}" >"$work/archive" 2>"$said" || cannot "Debian's archive did not answer"
  while read -r package installed; do
    fixed=$(awk -v package="$package" -v security="$suite-security/main" \
      '$1 == package && $6 == security && !found++ { print $3 }' "$work/archive")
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
  asked="$(grep -c '^deb ' "$1") packages of Debian and $(grep -c '^py ' "$1") of Python"
}

alpine_and_postgresql() {  # <list>
  local alpine version latest released supported ended repository
  alpine=$(sed -nE 's/^apk alpine-release ([0-9]+\.[0-9]+)\..*/\1/p' "$1")
  version=$(sed -n 's/^postgresql //p' "$1")

  # A list that does not name this major and its newest minor is no answer.
  curl -fsS --max-time 60 https://www.postgresql.org/versions.json >"$work/releases" 2>"$said" \
    || cannot "PostgreSQL's list of its releases did not answer"
  read -r latest released supported ended < <(jq -r --arg major "${version%.*}" '.[] | select(.major == $major)
    | "\(.latestMinor) \(.relDate) \(.supported) \(.eolDate)"' "$work/releases" 2>"$said") || true
  [[ "${latest-} ${supported-}" =~ ^[0-9]+\ (true|false)$ ]] \
    || cannot "PostgreSQL's list of its releases does not name ${version%.*} and its newest minor"
  {
    if ((${version#*.} < latest)); then echo "postgresql $version -> ${version%.*}.$latest (of $released)"; fi
    if [[ "$supported" == false ]]; then echo "postgresql $version -> a newer major: no more fixes since $ended"; fi
  } >"$work/waiting"

  # Alpine's database names, of each source package, every version that mended something; under 0, which is older than
  # any that is installed, what never touched it.
  for repository in main community; do
    curl -fsS --max-time 60 "https://secdb.alpinelinux.org/v$alpine/$repository.json" >"$work/answer" 2>"$said" \
      || cannot "Alpine's security database did not answer"
    jq -er --arg of "v$alpine $repository" 'select("\(.distroversion) \(.reponame)" == $of) | .packages[].pkg
      | .name as $source | .secfixes | keys[] | "\($source) \(.)"' \
      "$work/answer" >>"$work/fixes" 2>"$said" \
      || cannot "Alpine's security database does not answer about $repository of v$alpine"
  done
  # The newest of them is what mends a package, if it is newer than the one installed. apk itself compares two versions;
  # one that it cannot read is named, not passed over.
  { sed -n 's/^apk //p' "$1"; echo 'openssl 0 openssl'; } \
    | awk 'NR == FNR { fixes[$1] = fixes[$1] " " $2; next } { print $1, $2 fixes[$3] }' "$work/fixes" - \
    | docker run --rm -i --network none "alpine:$alpine" sh -euc 'while read -r package installed fixes; do
        newest=$installed
        for fixed in $fixes; do
          case $(apk version -t "$newest" "$fixed" || true) in
            ">" | "=") ;;
            "<") newest=$fixed ;;
            *) newest=$fixed; break ;;
          esac
        done
        if [ "$newest" != "$installed" ]; then echo "apk $package $installed -> $newest"; fi
      done' >"$work/open" 2>"$said" || cannot "Alpine's apk did not compare the versions"
  grep -q '^apk openssl 0 -> ' "$work/open" \
    || cannot "Alpine's answer does not name openssl 0, asked last and certainly old"
  sed '/^apk openssl 0 -> /d' "$work/open" >>"$work/waiting"
  asked="$(grep -c '^apk ' "$1") packages of Alpine $alpine and PostgreSQL $version"
}

build() {  # <image>: the digest of its build for the host's platform, by the registry
  # --raw: one request. --format fetches every build of the image, and Docker Hub counts them (100 an hour for a host).
  docker buildx imagetools inspect --raw "$1" 2>"$said" | jq -er '.manifests[]
    | select(.platform.os == "linux" and .platform.architecture == "amd64") | .digest
    | select(test("^sha256:[0-9a-f]{64}$"))' 2>>"$said"
}

check() {  # <list>
  local section="The database's image and the helper's" asked pin tag pinned='' newest=''
  formed "$1" "$1"
  case $system in
    'Debian 12') section="The image's Debian packages and its Python" && debian_and_pypi "$1" ;;
    'Debian 13') debian_and_pypi "$1" ;;
    Alpine) alpine_and_postgresql "$1" ;;
  esac
  # Another's image: was it built anew since it was pinned? Not by the digest of the whole, which changes too when the
  # build for another platform comes some days after ours.
  if [[ "$system" != 'Debian 12' && -s "$work/waiting" ]] && ! grep -q '^postgresql ' "$work/waiting"; then
    read -r _ pin _ <"$1"
    tag=${pin%@*}
    pinned=$(build "$pin") && newest=$(build "$tag") \
      || cannot "the registry does not say which build of $tag is pinned and which is the newest"
  fi
  head -n 1 "$1"
  echo "Asked about $asked."
  if [[ ! -s "$work/waiting" ]]; then
    echo 'Nothing waits.'
    return
  fi
  cat "$work/waiting"
  if [[ -n "$newest" && "$newest" == "$pinned" ]]; then
    echo "These wait for the image's maker: there is no newer build of $tag, so there is nothing to take yet."
    return
  fi
  if [[ -n "$newest" ]]; then echo "There is a newer build of $tag."; fi
  echo "These wait. How a release takes them: cpt-studio/ops/INSTALL.md, $section."
  exit 1
}

case "$#:${1-}" in
  2:list) list "$2" ;;
  2:check) check "$2" ;;
  *) cannot 'use "cpt-studio-packages.sh list <image>" or "cpt-studio-packages.sh check <list>"' ;;
esac
