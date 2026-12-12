#!/bin/bash
cd /app
out="$1"
python -m pytest tests/unit tests/functional -q --no-header -p no:cacheprovider -rA 2>&1 > "$GUARD_TMP/pytest.log" || true
grep -E '^PASSED ' "$GUARD_TMP/pytest.log" | sed 's/^PASSED //' | sort -u > "$out"
[ -s "$out" ] || { tail -20 "$GUARD_TMP/pytest.log"; exit 2; }
exit 0
