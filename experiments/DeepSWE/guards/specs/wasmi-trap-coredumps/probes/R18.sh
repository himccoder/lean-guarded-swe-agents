#!/bin/bash
# R18 (process): the work is committed on a new branch created from main; nothing left uncommitted.
cd /app || exit 2
git config --global --add safe.directory /app >/dev/null 2>&1
br=$(git symbolic-ref --short -q HEAD)
if [ -z "$br" ]; then
  echo "HEAD is detached; the task asks to work on a new branch created from main and commit everything"; exit 1
fi
if [ "$br" = main ] || [ "$br" = master ]; then
  echo "current branch is '$br'; the task asks to work on a new branch created from main and commit everything"; exit 1
fi
if git rev-parse -q --verify refs/heads/main >/dev/null && ! git merge-base --is-ancestor main HEAD; then
  echo "branch '$br' does not contain main; it must be created from main"; exit 1
fi
st=$(git status --porcelain --untracked-files=all)
if [ -n "$st" ]; then
  echo "branch '$br' has uncommitted changes; the task says to commit everything. git status --porcelain:"
  echo "$st" | head -n 3 | sed 's/^/  /'; exit 1
fi
if git rev-parse -q --verify refs/heads/main >/dev/null && [ "$(git rev-parse HEAD)" = "$(git rev-parse main)" ]; then
  echo "branch '$br' has no commits beyond main; commit the work"; exit 1
fi
exit 0
