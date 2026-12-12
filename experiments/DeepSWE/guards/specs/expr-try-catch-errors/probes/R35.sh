#!/bin/bash
# R35: the work is on a new branch created from main (the repo's default branch, base commit 851b241).
BASE=851b241a301f7c74646e65e4009c69cf290993a8
g() { git -c safe.directory='*' "$@"; }
b=$(g rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "cannot read the current git branch"; exit 2; }
case "$b" in
  main|master|HEAD)
    echo "HEAD is on '$b'; expected the work on a new branch created from main (git checkout -b <name>), with the changes committed there"
    exit 1 ;;
esac
if ! g merge-base --is-ancestor "$BASE" HEAD 2>/dev/null; then
  echo "branch '$b' does not start from main: base commit ${BASE:0:7} is not an ancestor of HEAD"
  exit 1
fi
exit 0
