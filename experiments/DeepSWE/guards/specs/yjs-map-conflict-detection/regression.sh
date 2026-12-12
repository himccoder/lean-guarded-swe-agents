#!/bin/bash
# Runs the repo's whole existing test suite (node tests/index.js, ~40 s); writes "group: name" of each passing test to $1.
OUT=$1
cd /app || exit 2
LOG=${GUARD_TMP:-/tmp}/reg_$$.log
NODE_ENV=development timeout 800 node tests/index.js --repetition-time 50 > "$LOG" 2>&1
if ! grep -q '^\[[0-9]*/[0-9]*\] ' "$LOG"; then echo "test runner produced no test lines" >&2; tail -5 "$LOG" >&2; exit 2; fi
awk '/^\[[0-9]+\/[0-9]+\] /{ if (name != "" && ok) print name; name=$0; sub(/^\[[0-9]+\/[0-9]+\] /, "", name); ok=0; next }
     /^Success: /{ ok=1 }
     /^(Failure|Error|FAIL)/{ ok=0 }
     END{ if (name != "" && ok) print name }' "$LOG" | sort -u > "$OUT"
rm -f "$LOG"
exit 0
