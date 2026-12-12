#!/bin/bash
# R26: the work is on a new branch created from the default branch (here "master"; "main" does not exist).
BASE=bc2796e01998ebc2d40818323f93113aed2542ea
G=(git -c safe.directory='*' -C /app)
br=$("${G[@]}" symbolic-ref --short -q HEAD)
if [ -z "$br" ]; then echo "HEAD is detached; expected the work to be on a new named branch"; exit 1; fi
if [ "$br" = master ] || [ "$br" = main ]; then
  echo "current branch is '$br'; expected the work on a new branch created from it (e.g. git checkout -b bounded-memory)"; exit 1
fi
if ! "${G[@]}" merge-base --is-ancestor "$BASE" HEAD 2>/dev/null; then
  echo "branch '$br' does not contain the starting commit $BASE (expected a branch created from master/main)"; exit 1
fi
exit 0
