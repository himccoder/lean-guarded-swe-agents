#!/bin/bash
# usage: run.sh <probe-name>   (runs probes/<name>.mts through tsx as ESM, strict mode)
cd /app || exit 2
name="$1"
mkdir -p "$GUARD_TMP/p"
cp /guard/probes/lib.mts "$GUARD_TMP/p/lib.mts"
cp "/guard/probes/$name.mts" "$GUARD_TMP/p/$name.mts"
[ -x node_modules/.bin/tsx ] || { echo "tsx missing"; exit 2; }
out=$(cd /app && timeout 200 node_modules/.bin/tsx "$GUARD_TMP/p/$name.mts" 2>&1)
rc=$?
if [ $rc -eq 0 ]; then exit 0; fi
if [ $rc -eq 42 ]; then echo "$out"; exit 1; fi
echo "probe harness error (rc=$rc): $(echo "$out" | head -5)" >&2
exit 2
