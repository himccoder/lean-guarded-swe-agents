#!/bin/bash
# Runs the repo's existing non-snapshot test suite (tests/ minus tests/snapshot_tests) with pytest-xdist
# and writes the node ID of every passing test to $1.
out="$1"
[ -n "$out" ] || { echo "usage: regression.sh <out_file>"; exit 2; }
cd /app || exit 2
log="$(mktemp -d)/regression.log"
timeout 1000 python -m pytest tests --ignore=tests/snapshot_tests -n 2 -q -p no:cacheprovider -rA \
  > "$log" 2>&1
rc=$?
grep -E '^PASSED ' "$log" | sed -E 's/^PASSED //' | sort -u > "$out"
if [ ! -s "$out" ]; then
  echo "regression: no passing tests recorded (pytest exit $rc)"; tail -20 "$log"; exit 2
fi
echo "regression: pytest exit $rc, $(wc -l < "$out" | tr -d ' ') passing tests"
exit 0
