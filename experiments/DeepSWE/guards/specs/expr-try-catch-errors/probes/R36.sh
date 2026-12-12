#!/bin/bash
# R36: everything is committed (no modified, staged or untracked files left in the working tree).
st=$(git -c safe.directory='*' status --porcelain 2>/dev/null) || { echo "git status failed"; exit 2; }
if [ -n "$st" ]; then
  n=$(printf '%s\n' "$st" | wc -l | tr -d ' ')
  echo "git status shows $n uncommitted path(s); expected everything committed. First ones:"
  printf '%s\n' "$st" | head -n 3
  exit 1
fi
exit 0
