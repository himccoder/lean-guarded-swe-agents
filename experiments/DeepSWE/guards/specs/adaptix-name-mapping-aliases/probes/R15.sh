#!/bin/bash
# Probe R15 (process): the work is committed on a new branch created from main; nothing is left uncommitted.
cd /app 2>/dev/null || { echo "probe could not evaluate: /app missing"; exit 2; }
BASE=a691069fcadf9131e5f7a5a130a022dc678f3e1d
G() { git -c safe.directory='*' "$@"; }
G rev-parse --git-dir >/dev/null 2>&1 || { echo "probe could not evaluate: /app is not a git repository"; exit 2; }
BR=$(G rev-parse --abbrev-ref HEAD 2>/dev/null)
if [ "$BR" = "main" ] || [ "$BR" = "HEAD" ] || [ -z "$BR" ]; then
  echo "work must be committed on a new branch created from main; current HEAD is '${BR:-unknown}' (git checkout -b <branch>; git add -A; git commit)"
  exit 1
fi
if ! G merge-base --is-ancestor "$BASE" HEAD 2>/dev/null; then
  echo "branch '$BR' does not start from main (base commit ${BASE:0:8} is not an ancestor of HEAD)"
  exit 1
fi
if [ "$(G rev-parse HEAD)" = "$BASE" ]; then
  echo "branch '$BR' has no commits on top of main: commit your changes (git add -A; git commit)"
  exit 1
fi
DIRTY=$(G status --porcelain --untracked-files=all 2>/dev/null | head -n 3)
if [ -n "$DIRTY" ]; then
  echo "uncommitted changes remain (commit everything when done; git add -A; git commit):"
  echo "$DIRTY"
  exit 1
fi
exit 0
