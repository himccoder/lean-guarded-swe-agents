# usage: source /guard/probes/lib.sh; run_ts R1
# Copies /guard/probes/<id>.test.ts into src/zz_guard_<id>.test.ts, runs it with vitest, reports failed checks.
run_ts() {
  id="$1"
  cd /app || exit 2
  trap 'rm -f /app/src/zz_guard_*' EXIT
  cp "/guard/probes/$id.test.ts" "src/zz_guard_$id.test.ts" || exit 2
  cp /guard/probes/guardlib.ts src/zz_guard_lib.ts || exit 2
  timeout 240 npx vitest run "src/zz_guard_$id.test.ts" --reporter=json --outputFile="$GUARD_TMP/o.json" > "$GUARD_TMP/log" 2>&1
  node /guard/probes/report.mjs "$GUARD_TMP/o.json" "$GUARD_TMP/log"
  exit $?
}
