#!/bin/bash
cd /app
g="git -c safe.directory=* "
br=$($g rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "not a git repo"; exit 2; }
base=b46fa3a2723635aa29cc012538df4867ac2ac006
if [ "$br" = "main" ] || [ "$br" = "master" ] || [ "$br" = "HEAD" ]; then
  echo "Work must be on a new branch from main, but the current branch is '$br'."; exit 1
fi
n=$($g rev-list --count $base..HEAD)
if [ "$n" = "0" ]; then echo "No commit on branch '$br' beyond the base commit; commit everything when done."; exit 1; fi
dirty=$($g status --porcelain | grep -v -E '(\.egg-info|__pycache__|\.pyc|^.. build/|\.pytest_cache|\.stestr)' | head -5)
if [ -n "$dirty" ]; then echo "Uncommitted changes remain (commit everything):"; echo "$dirty"; exit 1; fi
exit 0
