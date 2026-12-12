# Shared helper: run_guard <id>  (reads a vitest test body from stdin, prepends prelude.ts)
GUARD_DIR=/guard/probes
run_guard() {
  local id="$1"
  local f="/app/packages/core/tests/zz_guard_${id}.test.ts"
  trap 'rm -f "$f"' EXIT
  { cat "$GUARD_DIR/prelude.ts"; cat; } > "$f"
  cd /app/packages/core || exit 2
  rm -f "$GUARD_TMP/r.json"
  timeout 240 npx vitest run "tests/zz_guard_${id}.test.ts" --reporter=json --outputFile="$GUARD_TMP/r.json" >"$GUARD_TMP/log" 2>&1
  node "$GUARD_DIR/parse.mjs" "$GUARD_TMP/r.json" "$GUARD_TMP/log"
  local rc=$?
  rm -f "$f"
  exit $rc
}
