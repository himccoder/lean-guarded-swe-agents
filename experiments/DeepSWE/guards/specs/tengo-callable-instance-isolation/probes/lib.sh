#!/bin/bash
# usage: bash lib.sh <case>   (called by probes/Rn.sh)
CASE="$1"
if [ -f "$GUARD_SHARED/build_failed" ]; then
  if [ "$CASE" = "r0" ]; then
    echo "the working tree does not build against the public API (go build of a small driver failed):"
    head -c 1500 "$GUARD_SHARED/build.log" | head -8
    exit 1
  fi
  echo "driver did not build (see R0)"; exit 2
fi
[ -x "$GUARD_SHARED/gp" ] || { echo "driver binary missing"; exit 2; }
cd /app
timeout 120 "$GUARD_SHARED/gp" "$CASE"
rc=$?
if [ $rc -eq 124 ]; then echo "case $CASE did not finish within 120s (hang or deadlock when calling a script function from Go?)"; exit 1; fi
exit $rc
