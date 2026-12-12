#!/bin/bash
# R15 (process): work was committed on a new branch (not main), everything committed.
cd /app || exit 2
git config --global --add safe.directory /app >/dev/null 2>&1
branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 2
head=$(git rev-parse HEAD) || exit 2
base=9c434858b2b522002f8c5eb4a554fa8836a7cf3c
dirty=$(git status --porcelain 2>/dev/null | head -5)
problems=()
if [ "$branch" = "main" ] || [ "$branch" = "master" ] || [ "$branch" = "HEAD" ]; then
  problems+=("current branch is '$branch'; the task asks for a new branch from main")
fi
if [ "$head" = "$base" ]; then problems+=("HEAD is still the starting commit; nothing was committed"); fi
if [ -n "$dirty" ]; then problems+=("uncommitted or untracked changes remain: $(echo "$dirty" | tr '\n' ';' | cut -c1-200)"); fi
if [ ${#problems[@]} -eq 0 ]; then exit 0; fi
for p in "${problems[@]}"; do echo "$p"; done
exit 1
