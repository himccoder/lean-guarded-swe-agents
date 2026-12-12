#!/bin/bash
# Runs the repo's whole existing pytest suite (about 30 s) and records passing test node ids.
cd /app
OUT="$1"
LOG="${GUARD_TMP:-/tmp}/regression.log"
PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider -rA --timeout=300 > "$LOG" 2>&1
if ! grep -qE "^(PASSED|FAILED|ERROR) " "$LOG"; then
  tail -20 "$LOG"
  exit 2
fi
grep -E "^PASSED " "$LOG" | sed -E 's/^PASSED //' | sort -u > "$OUT"
exit 0
