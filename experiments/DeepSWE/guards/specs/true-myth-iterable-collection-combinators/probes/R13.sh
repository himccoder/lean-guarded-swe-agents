#!/bin/bash
# Process: work on a new branch from main and commit everything.
cd /app
git config --global --add safe.directory /app 2>/dev/null
branch=$(git symbolic-ref --short -q HEAD) || { echo "HEAD is detached; expected work committed on a new branch created from main"; exit 1; }
base=d8fbebc75de4991a32354518beff1abf628d0b07
git cat-file -e "$base^{commit}" 2>/dev/null || { echo "cannot find the base commit in this repository"; exit 2; }
if [ "$branch" = "main" ] || [ "$branch" = "master" ]; then
  echo "currently on branch '$branch'; expected the work on a new branch created from main (git switch -c <name>) and committed"
  exit 1
fi
if ! git merge-base --is-ancestor "$base" HEAD; then echo "current branch '$branch' does not descend from the main base commit"; exit 1; fi
if [ "$(git rev-parse HEAD)" = "$base" ]; then echo "branch '$branch' has no new commit; commit your changes"; exit 1; fi
dirty=$(git status --porcelain | grep -v 'zz_guard' | head -5)
if [ -n "$dirty" ]; then echo "uncommitted changes remain (commit everything):"; echo "$dirty"; exit 1; fi
exit 0
