#!/bin/bash
# Runs the repo's whole non-snapshot pytest suite (~2 min on base under emulation with -n 2) and writes the
# IDs of passing tests to $1. Snapshot tests (tests/snapshot_tests) are skipped: they are slow SVG comparisons.
out="$1"
cd /app || exit 2
log="$(mktemp)"
timeout 1050 python -m pytest tests --ignore=tests/snapshot_tests -p no:cacheprovider -q -rA -n 2 >"$log" 2>&1
grep -E '^PASSED ' "$log" | sed -E 's/^PASSED //' | sort -u >"$out"
if [ ! -s "$out" ]; then
  echo "regression: no passing tests recorded"; tail -n 20 "$log"
  exit 2
fi
tail -n 1 "$log"
exit 0
