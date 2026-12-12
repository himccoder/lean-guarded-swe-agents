# Shared helper: build a vitest file from header.ts + probes/<ID>.body.ts, run it, map the result to an exit code.
run_probe() {
  local id="$1"
  local pkg=/app/packages/happy-dom
  local tf="$pkg/test/zz_guard_${id}.test.ts"
  local res="$GUARD_TMP/${id}.result"
  rm -f "$res"
  trap 'rm -f "$tf"' EXIT
  {
    cat /guard/probes/header.ts
    echo "async function body(): Promise<void> {"
    cat "/guard/probes/${id}.body.ts"
    echo "}"
    cat /guard/probes/footer.ts
  } > "$tf"
  cd "$pkg" || exit 2
  GUARD_RESULT="$res" timeout 240 npx vitest run "test/zz_guard_${id}.test.ts" --testTimeout=120000 --reporter=dot > "$GUARD_TMP/${id}.vitest.log" 2>&1
  if [ ! -s "$res" ]; then
    if [ "$id" = "R0" ] && grep -qiE "error|failed|cannot|unexpected" "$GUARD_TMP/${id}.vitest.log"; then
      echo "the working tree does not build/import (R0 smoke could not run); vitest output:"
      grep -iE "error|failed|cannot|unexpected" "$GUARD_TMP/${id}.vitest.log" | head -n 4
      exit 1
    fi
    echo "probe could not run (no result written); vitest tail:"
    tail -n 4 "$GUARD_TMP/${id}.vitest.log"
    exit 2
  fi
  local code
  code=$(head -n 1 "$res")
  tail -n +2 "$res" | head -n 6
  exit "$code"
}
