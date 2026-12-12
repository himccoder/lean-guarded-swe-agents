#!/bin/bash
# usage: regression.sh <out_file>; writes ids of passing tests
out="$1"
cd /app/libs/core || exit 2
python -m pytest tests/unit_tests/runnables tests/unit_tests/test_imports.py \
  -p no:cacheprovider -q -rA --no-header -o addopts="" -n 2 > "$GUARD_TMP/reg.log" 2>&1
grep -E '^PASSED ' "$GUARD_TMP/reg.log" | sed 's/^PASSED //' | sort -u > "$out"
n=$(wc -l < "$out")
if [ "$n" -lt 100 ]; then tail -20 "$GUARD_TMP/reg.log"; exit 2; fi
exit 0
