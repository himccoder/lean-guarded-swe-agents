#!/bin/bash
# Existing top-level tests touching routing, routers, deprecated, middleware, openapi generation.
cd /app || exit 2
OUT="$1"
FILES=$(grep -lE "deprecated|include_router|APIRouter|add_api_route|add_middleware|openapi" tests/test_*.py 2>/dev/null | grep -v "tests/test_tutorial" | sort)
[ -z "$FILES" ] && exit 2
python -m pytest -p no:sugar -p no:cacheprovider -q -rA $FILES -o addopts="" 2>&1 | tee "${GUARD_TMP:-/tmp}/reg.log" | tail -3
grep -E "^PASSED " "${GUARD_TMP:-/tmp}/reg.log" | sed 's/^PASSED //' | sort -u > "$OUT"
[ -s "$OUT" ] || exit 2
exit 0
