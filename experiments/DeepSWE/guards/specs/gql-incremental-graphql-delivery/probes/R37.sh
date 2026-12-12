#!/bin/bash
# R37: everything is committed: at least one commit beyond the base, and a clean working tree
cd /app || exit 2
G="git -c safe.directory=/app"
BASE=f07c89f8f065010a36b4263eded209b2b1d37063
head=$($G rev-parse HEAD 2>/dev/null) || { echo "git rev-parse failed"; exit 2; }
st=$($G status --porcelain 2>/dev/null) || { echo "git status failed"; exit 2; }
if [ -n "$st" ]; then
  echo "uncommitted changes remain (git status --porcelain):"
  echo "$st" | head -3
  exit 1
fi
if [ "$head" = "$BASE" ]; then echo "no commit beyond the base commit $BASE; expected the work to be committed"; exit 1; fi
echo "clean tree, HEAD $head"; exit 0
