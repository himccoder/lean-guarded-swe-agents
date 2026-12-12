#!/bin/bash
# R19: the work is committed on a new branch created from the starting branch: HEAD is a named branch other than
# master/main, it descends from the starting commit and has at least one new commit, and git status shows no
# uncommitted changes to tracked files and no untracked (non-ignored) files.
set -u
BASE=bc2796e01998ebc2d40818323f93113aed2542ea
cd /app || exit 2
g() { git -c safe.directory='*' -C /app "$@"; }
br=$(g rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "cannot evaluate: git rev-parse failed"; exit 2; }
head=$(g rev-parse HEAD 2>/dev/null) || { echo "cannot evaluate: git rev-parse HEAD failed"; exit 2; }
st=$(g status --porcelain --untracked-files=normal 2>/dev/null) || { echo "cannot evaluate: git status failed"; exit 2; }
if [ -n "$st" ]; then
  echo "git status shows uncommitted changes in /app ($(printf '%s\n' "$st" | wc -l) entries, e.g. $(printf '%s\n' "$st" | head -3 | tr '\n' ';')); the task says to commit everything when done (commit, or remove scratch files)"
  exit 1
fi
case "$br" in
  HEAD) echo "HEAD is detached; the task says to work in a new branch created from main and commit everything there"; exit 1 ;;
  master|main) echo "the work is on branch '$br'; the task says to work in a new branch created from main (git checkout -b <name>) and commit everything there"; exit 1 ;;
esac
if ! g merge-base --is-ancestor "$BASE" HEAD 2>/dev/null; then
  echo "branch '$br' does not descend from the starting commit ${BASE:0:7} of main; create the new branch from main"; exit 1
fi
if [ "$head" = "$BASE" ]; then
  echo "branch '$br' has no commits beyond the starting commit ${BASE:0:7}; commit the implementation"; exit 1
fi
exit 0
