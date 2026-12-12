#!/bin/bash
# process: new branch from main, everything committed
cd /app || exit 2
BR=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 2
BASE=f66fc061fde4f764b113ededa09be63dae564159
AHEAD=$(git rev-list --count "$BASE"..HEAD 2>/dev/null || echo 0)
DIRTY=$(git status --porcelain 2>/dev/null | grep -v 'zz_guard_' | head -5)
if [ "$BR" = "main" ] || [ "$BR" = "master" ] || [ "$BR" = "HEAD" ]; then
  echo "work must be on a NEW branch created from main; current branch is '$BR' (run: git checkout -b <new-branch> and commit there)"; exit 1
fi
if [ "$AHEAD" -lt 1 ]; then echo "branch '$BR' has no commits beyond the base commit; commit your changes"; exit 1; fi
if [ -n "$DIRTY" ]; then echo "uncommitted changes remain (commit everything):"; echo "$DIRTY"; exit 1; fi
exit 0
