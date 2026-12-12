#!/bin/bash
# usage: run.sh <probe.mjs>   (executes with the repo's node)
cd /app/packages/core || exit 2
node --experimental-transform-types --no-warnings "$1" 2>"$GUARD_TMP/stderr.txt"
rc=$?
if [ $rc -ne 0 ] && [ $rc -ne 1 ]; then echo "probe crashed (rc=$rc)"; head -5 "$GUARD_TMP/stderr.txt"; exit 2; fi
exit $rc
