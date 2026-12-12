#!/bin/bash
# R36 (process): the work is committed on a new branch created from main; nothing is left uncommitted.
set -u
cd /app || exit 2
git config --global --add safe.directory /app >/dev/null 2>&1
BASE=0bdc95715fa58f64e3fd6e63b0f89be8733cbbab
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "could not evaluate: git rev-parse failed"; exit 2; }
bad=0
if [ "$br" = main ] || [ "$br" = master ] || [ "$br" = HEAD ]; then
  echo "expected the work on a new branch created from main; HEAD is on '$br'"; bad=1
fi
if ! git merge-base --is-ancestor "$BASE" HEAD 2>/dev/null; then
  echo "expected the branch to start from main (base commit ${BASE:0:12}); it does not contain it"; bad=1
elif [ "$(git rev-parse HEAD)" = "$BASE" ]; then
  echo "expected the changes to be committed; HEAD is still the base commit ${BASE:0:12}"; bad=1
fi
dirty=$(git status --porcelain --untracked-files=all 2>/dev/null | head -3 | tr '\n' ';')
if [ -n "$dirty" ]; then
  echo "expected everything committed; git status shows uncommitted changes: $dirty"; bad=1
fi
[ "$bad" -eq 0 ] && { echo "OK: committed on branch '$br'"; exit 0; }
exit 1
