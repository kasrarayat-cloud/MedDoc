#!/usr/bin/env bash
# Does this pull request do nothing but add papers of an act? Exit 0: yes. Exit 1: no, or it cannot be told.
#
# .github/workflows/test.yml asks once, and only a yes leaves out the older application's suite, 23 of that job's 25
# minutes. A release lands its declaration and its report as pull requests of one new file each, and whoever uses the
# site is asked to stay off it while the declaration's checks run. No test reads a paper that is new in these two
# folders: those that read papers name old ones. Every other step runs, and main's run after the merge runs them all.
#
# Everything else is a no: another file, another folder, a paper changed, renamed or removed, a link, a push, a run
# started by hand, and every command that fails. scripts/ci/is-docs-only.sh is an older and wider rule that nothing
# calls: it passes a changed or removed paper too.
set -uo pipefail
no() { echo "every test runs: $1" >&2; exit 1; }

[ "${GITHUB_EVENT_NAME:-}" = pull_request ] || no "this is no pull request's run (${GITHUB_EVENT_NAME:-no event named})"
# GitHub tests a pull request by merging it into its base: two parents, the base first
commits=$(git rev-list --parents -n 1 HEAD) || no 'the commit cannot be read'
[ "$(wc -w <<< "$commits")" -eq 3 ] || no 'the commit is no merge of two'
changes=$(git diff --raw HEAD^1 HEAD --) || no 'the change cannot be read'
[ -n "$changes" ] || no 'the change is empty'
# a file that was not there before, a plain one, directly in one of the two folders (git puts a strange name in quotes)
paper=$'^:000000 100644 0+ [0-9a-f]+ A\tdocs/(foundation/mutations|deploy-reports)/[A-Za-z0-9][A-Za-z0-9._-]*[.]md$'
others=$(grep -cvE "$paper" <<< "$changes")
[ "$others" = 0 ] || no "$others of its $(wc -l <<< "$changes") changes are more than a new paper"
echo "only new papers: $(cut -f 2 <<< "$changes" | paste -sd ' ')" >&2
