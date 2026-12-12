#!/bin/bash
# R27: everything is committed (no modified, staged or untracked files).
cd /app || { echo "cannot cd to /app"; exit 2; }
st=$(git -c safe.directory=/app status --porcelain --untracked-files=all 2>/dev/null) || { echo "git status failed"; exit 2; }
if [ -n "$st" ]; then
  n=$(printf '%s\n' "$st" | wc -l | tr -d ' ')
  echo "git status shows $n uncommitted path(s); the task asks to commit everything. First: $(printf '%s\n' "$st" | head -3 | tr '\n' ';')"
  exit 1
fi
exit 0
