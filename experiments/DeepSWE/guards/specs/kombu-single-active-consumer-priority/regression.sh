#!/bin/bash
# Existing unit tests for the areas the task touches: virtual transport base, memory/filesystem transports,
# entity (Queue), messaging (Consumer), simple/connection tests that use the memory transport.
out="$1"
LOG="${GUARD_TMP:-/tmp}/reg.log"
cd /app || exit 2
export PYTHONDONTWRITEBYTECODE=1 CI=1
timeout 840 python -m pytest -q -rA -p no:cacheprovider --no-header \
  t/unit/transport/virtual t/unit/transport/test_memory.py t/unit/transport/test_filesystem.py \
  t/unit/test_entity.py t/unit/test_messaging.py t/unit/test_simple.py t/unit/test_connection.py \
  > "$LOG" 2>&1
rc=$?
[ $rc -ge 2 ] && [ $rc -ne 1 ] && { tail -5 "$LOG"; exit 2; }
grep -E '^PASSED ' "$LOG" | sed 's/^PASSED //' | sort -u > "$out"
[ -s "$out" ] || exit 2
exit 0
