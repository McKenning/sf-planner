#!/bin/sh
# calver.sh [<commit>] [--branch]   prints the calendar version of a commit: YYYY.MM.DD.N
#   YYYY.MM.DD  the commit's committer date in America/Denver
#   N           how many first-parent ancestors of the commit (itself included) carry that same date
#   --branch    appends +<7-char sha>: a build that is not a release from the default branch
# Derived from git only: no tags, no counter file. Reference implementation; keep it byte-identical in every repo.
set -eu
c="${1:-HEAD}"; suffix=""
[ "${2:-}" = "--branch" ] && suffix="+$(git rev-parse --short=7 "$c")"
d="$(TZ=America/Denver git show -s --format=%cd --date=format-local:%Y.%m.%d "$c")"
n="$(TZ=America/Denver git log --first-parent --format=%cd --date=format-local:%Y.%m.%d "$c" | grep -cx "$d")"
echo "$d.$n$suffix"
