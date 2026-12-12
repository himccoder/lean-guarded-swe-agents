#!/bin/bash
# "work in a new branch from main and commit everything": HEAD is on a branch other than main/master,
# contains commits beyond the base commit, and no tracked file has uncommitted changes.
cd /app
base=1454d2bc0f378d7f34766afafee68a77e7b85995
git config --global --add safe.directory /app >/dev/null 2>&1
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "not a git repository"; exit 2; }
msgs=()
if [ "$br" = "main" ] || [ "$br" = "master" ]; then msgs+=("current branch is '$br'; the work must be on a new branch created from main"); fi
if [ "$(git rev-parse HEAD)" = "$base" ] || ! git merge-base --is-ancestor "$base" HEAD 2>/dev/null; then
  msgs+=("HEAD has no commit on top of the base commit; commit the changes")
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then msgs+=("tracked files have uncommitted changes; commit everything"); fi
if [ ${#msgs[@]} -gt 0 ]; then printf '%s\n' "${msgs[@]}"; exit 1; fi
exit 0
