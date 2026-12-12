#!/bin/bash
# Process: work on a new branch from main and commit everything.
cd /app || exit 2
git config --global --add safe.directory /app >/dev/null 2>&1
br=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 2
msgs=()
if [ "$br" = "main" ] || [ "$br" = "master" ] || [ "$br" = "HEAD" ]; then
  msgs+=("current branch is '$br'; the task requires working on a new branch created from main")
fi
base=d34a5e2a6c5eb0f0955039775f5b9538424b58ff
n=$(git rev-list --count "$base"..HEAD 2>/dev/null)
if [ "${n:-0}" -lt 1 ]; then msgs+=("no commit exists on top of the base commit; commit your work"); fi
dirty=$(git status --porcelain --untracked-files=all 2>/dev/null | grep -v 'zz_guard_' | head -5)
if [ -n "$dirty" ]; then msgs+=("uncommitted changes remain (commit everything):"); msgs+=("$dirty"); fi
if [ ${#msgs[@]} -gt 0 ]; then printf '%s\n' "${msgs[@]}" | head -5; exit 1; fi
exit 0
