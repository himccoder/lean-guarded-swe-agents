#!/bin/bash
# run the repo's existing test suite, write passing node ids to $1
cd /app || exit 2
out="$1"
python -m pytest -p no:cacheprovider -q -rA --no-cov tests > "$GUARD_TMP/reg.txt" 2>&1
grep -E '^PASSED ' "$GUARD_TMP/reg.txt" | sed 's/^PASSED //' | sort -u > "$out"
[ -s "$out" ] || { tail -5 "$GUARD_TMP/reg.txt"; exit 2; }
exit 0
