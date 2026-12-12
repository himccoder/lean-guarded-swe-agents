#!/bin/bash
# R16: work is committed on a new (non-main) branch: HEAD is on a branch other than main, has commits
# beyond the base commit, and nothing (tracked or untracked, not ignored) is left uncommitted.
cd /app || { echo "cannot cd /app"; exit 2; }
BASE=04355e8b26d1ad5264ef62314a2bc46c4de58ed8
git() { command git -c safe.directory=/app "$@"; }
git rev-parse --verify -q HEAD >/dev/null || { echo "git HEAD not found (no information)"; exit 2; }
problems=()
branch="$(git symbolic-ref --short -q HEAD)"
if [ -z "$branch" ]; then
	problems+=("HEAD is detached; expected the work to be on a new branch created from main")
elif [ "$branch" = "main" ]; then
	problems+=("current branch is 'main'; the task asks to work on a new branch from main")
fi
if git cat-file -e "$BASE^{commit}" 2>/dev/null; then
	ahead="$(git rev-list --count "$BASE..HEAD" 2>/dev/null || echo 0)"
	[ "$ahead" = "0" ] && problems+=("HEAD has no commits beyond the base commit ${BASE:0:8}; commit your work")
fi
dirty="$(git status --porcelain 2>/dev/null)"
if [ -n "$dirty" ]; then
	n="$(printf '%s\n' "$dirty" | wc -l | tr -d ' ')"
	first="$(printf '%s\n' "$dirty" | head -3 | tr '\n' ';' | sed 's/;$//')"
	problems+=("$n uncommitted change(s) in the working tree (git status --porcelain: $first); commit everything")
fi
if [ ${#problems[@]} -eq 0 ]; then exit 0; fi
for p in "${problems[@]}"; do echo "$p"; done
exit 1
