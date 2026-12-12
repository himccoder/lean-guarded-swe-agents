#!/bin/bash
# process: work on a new branch from main and commit everything
cd /app || exit 2
git config --global --add safe.directory /app >/dev/null 2>&1
br=$(git branch --show-current 2>/dev/null)
dirty=$(git status --porcelain 2>/dev/null)
msgs=()
if [ -z "$br" ] || [ "$br" = "main" ] || [ "$br" = "master" ]; then
  msgs+=("current branch is '${br:-detached HEAD}'; the work must be committed on a new branch created from main")
fi
if [ -n "$dirty" ]; then
  msgs+=("uncommitted changes remain (commit everything): $(echo "$dirty" | head -4 | tr '\n' ';')")
fi
if git rev-parse --verify -q main >/dev/null && [ "$br" != "main" ] && [ -n "$br" ]; then
  if [ "$(git rev-list --count main..HEAD)" = "0" ]; then
    msgs+=("branch '$br' has no commits beyond main; commit the work")
  fi
fi
if [ ${#msgs[@]} -gt 0 ]; then
  printf '%s\n' "${msgs[@]}"
  exit 1
fi
exit 0
