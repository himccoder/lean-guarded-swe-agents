#!/bin/bash
# process: work is committed on a new branch created from main
cd /app || exit 2
BASE=7795050a749bd1111cbbdd9d0219b27226a8e710
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 2
head=$(git rev-parse HEAD)
if [ "$br" = "main" ] || [ "$br" = "master" ] || [ "$br" = "HEAD" ]; then
  echo "expected work on a new branch created from main, but the current branch is '$br'"; exit 1
fi
if [ "$head" = "$BASE" ] || ! git merge-base --is-ancestor $BASE HEAD; then
  echo "expected at least one new commit on top of the base commit on branch '$br'; HEAD is $head"; exit 1
fi
st=$(git status --porcelain | head -5)
if [ -n "$st" ]; then
  echo "expected everything to be committed, but git status shows:"; echo "$st"; exit 1
fi
exit 0
