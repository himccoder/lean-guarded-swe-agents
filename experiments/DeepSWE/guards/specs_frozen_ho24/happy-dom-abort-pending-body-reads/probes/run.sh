#!/bin/bash
# usage: run.sh <scenario> [arg]. Exit 0 ok, 1 violation (printed), 2 probe could not run.
SCN="$1"; ARG="${2:-}"
cd /app/packages/happy-dom || exit 2
F="test/zz_guard_$$.test.ts"
cp /guard/probes/scenarios.test.ts "$F" || exit 2
trap 'rm -f "$F"' EXIT
export GUARD_SCENARIO="$SCN" GUARD_ARG="$ARG" GUARD_RESULT="${GUARD_TMP:-/tmp}/result.$$"
rm -f "$GUARD_RESULT" "$GUARD_RESULT.error"
timeout 240 npx vitest run "$F" --testTimeout=120000 > "${GUARD_TMP:-/tmp}/vitest.$$.log" 2>&1
if [ -f "$GUARD_RESULT.error" ]; then echo "probe error: $(head -c 400 "$GUARD_RESULT.error")"; exit 2; fi
if [ ! -f "$GUARD_RESULT" ]; then echo "probe produced no result: $(tail -c 500 "${GUARD_TMP:-/tmp}/vitest.$$.log")"; exit 2; fi
if [ -s "$GUARD_RESULT" ]; then head -c 1200 "$GUARD_RESULT"; echo; exit 1; fi
exit 0
