#!/bin/bash
# R26: the work is on a new branch (not main) created from main (base commit is an ancestor of HEAD).
cd /app || { echo "cannot cd to /app"; exit 2; }
G="git -c safe.directory=/app"
BASE=9737a5ab723f79e59f0a83eb036a3d15fad6b054
branch=$($G rev-parse --abbrev-ref HEAD 2>/dev/null) || { echo "git rev-parse failed"; exit 2; }
if [ "$branch" = "HEAD" ]; then echo "HEAD is detached; expected the work to be on a new named branch created from main"; exit 1; fi
if [ "$branch" = "main" ] || [ "$branch" = "master" ]; then
  echo "current branch is '$branch'; the task asks to work on a new branch created from main"; exit 1
fi
if ! $G merge-base --is-ancestor "$BASE" HEAD 2>/dev/null; then
  echo "branch '$branch' does not contain main's commit $BASE; it should be created from main"; exit 1
fi
exit 0
