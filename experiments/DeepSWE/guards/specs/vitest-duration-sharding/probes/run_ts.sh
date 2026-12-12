#!/bin/bash
# usage: run_ts.sh R3   -> runs /guard/probes/R3.ts with tsx inside /app/test/core (so 'vite' resolves)
ID=$1
D=/app/test/core/zz_guard_$ID
mkdir -p "$D"
trap 'rm -rf "$D"' EXIT
cp /guard/probes/lib.ts "$D/lib.ts"
cp "/guard/probes/$ID.ts" "$D/probe.ts"
cd /app
export GUARD_ID=$ID
timeout 280 /app/node_modules/.bin/tsx --tsconfig /app/tsconfig.base.json "$D/probe.ts"
exit $?
