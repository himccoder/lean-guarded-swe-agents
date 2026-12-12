#!/bin/bash
# R0: smoke test of the feature: the tree builds, and the simplest stepped slices run
if [ "$(cat "$GUARD_SHARED/build.status" 2>/dev/null)" != "ok" ]; then
  echo "the interpreter does not build (go build .):"
  head -n 4 "$GUARD_SHARED/build.log" 2>/dev/null
  exit 1
fi
source /guard/probes/lib.sh
t 'echo([0, 1, 2, 3, 4, 5][0:6:2])' '[0, 2, 4]'
t 'echo("abcdef"[::2])' 'ace'
finish
