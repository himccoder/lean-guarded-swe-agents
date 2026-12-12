#!/bin/bash
# Runs the repo's existing unit + functional tests; writes IDs of passing tests to $1.
out="$1"
cd /app || exit 2
log="${GUARD_TMP:-/tmp}/pytest_reg.log"
timeout 850 python -m pytest tests -rA -q -p no:cacheprovider -o addopts="" > "$log" 2>&1
rc=$?
if [ $rc -ge 2 ] && ! grep -q "^PASSED " "$log"; then
  tail -20 "$log"
  exit 2
fi
grep -E "^PASSED " "$log" | sed 's/^PASSED //' | sort -u > "$out"
exit 0
