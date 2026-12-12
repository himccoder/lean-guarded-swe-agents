#!/bin/bash
# runs existing tests relevant to the area (db/cli insert/upsert/bulk/docs/create); writes passing IDs
out="$1"
cd /app || exit 2
python -m pytest -p no:cacheprovider -q -x --no-header -rA -n 2 \
  tests/test_cli_insert.py tests/test_cli_bulk.py tests/test_upsert.py tests/test_create.py tests/test_docs.py tests/test_cli.py tests/test_constructor.py tests/test_update.py tests/test_delete.py tests/test_tracer.py \
  > "$GUARD_TMP/reg.log" 2>&1 || true
grep -E '^PASSED ' "$GUARD_TMP/reg.log" | sed 's/^PASSED //' > "$out"
[ -s "$out" ] || { tail -20 "$GUARD_TMP/reg.log"; exit 2; }
exit 0
