#!/bin/bash
# The task asks for a new branch and everything committed.
cd /app || exit 2
git rev-parse --git-dir >/dev/null 2>&1 || { echo "not a git repo"; exit 2; }
branch=$(git rev-parse --abbrev-ref HEAD)
dirty=$(git status --porcelain | head -5)
base=8d17ba9f6ba8420cf05fddb94013bc221ed9a222
if [ "$branch" = "develop" ] || [ "$branch" = "main" ] || [ "$branch" = "master" ] || [ "$branch" = "HEAD" ]; then
  echo "Work must be on a new branch, but the current branch is '$branch'. Create a new branch (git checkout -b <name>) and commit everything there."
  exit 1
fi
if [ -n "$dirty" ]; then
  echo "Uncommitted changes remain (git status --porcelain):"; echo "$dirty"; echo "Commit everything."
  exit 1
fi
if [ "$(git rev-list --count $base..HEAD 2>/dev/null)" = "0" ]; then
  echo "Branch '$branch' has no commits beyond the base commit; commit your work."
  exit 1
fi
exit 0
