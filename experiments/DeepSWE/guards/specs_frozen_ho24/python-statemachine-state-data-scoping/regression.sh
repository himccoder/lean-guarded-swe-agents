#!/bin/bash
# Runs the repo's existing unit tests (tests/test_*.py, excluding the W3C SCXML suite and examples) plus the
# module doctests in statemachine/. Writes one id per passing test to $1.
out="$1"
cd /app || exit 2
export PYTHONDONTWRITEBYTECODE=1 CI=1
log="${GUARD_TMP:-/tmp}/regression_pytest.log"
mkdir -p "$(dirname "$log")"
python -m pytest tests/test_*.py tests/test_scxml_units.py statemachine \
  -o addopts="" --doctest-modules --doctest-continue-on-failure -p no:cacheprovider -p no:randomly \
  -q -rA --no-header -n 2 --timeout=120 > "$log" 2>&1
rc=$?
if grep -q "^PASSED " "$log"; then
  grep "^PASSED " "$log" | sed 's/^PASSED //' | sort -u > "$out"
  exit 0
fi
tail -20 "$log"
exit 2
