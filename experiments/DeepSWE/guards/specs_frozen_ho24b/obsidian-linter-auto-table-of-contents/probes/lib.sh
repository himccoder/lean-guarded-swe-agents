# usage: source /guard/probes/lib.sh; run_check R5 [exit-code-if-module-missing]
run_check() {
  local id="$1" missing="${2:-2}"
  local h="/app/__tests__/zz_guard_${id}.test.ts"
  cp /guard/probes/harness.test.ts "$h"
  trap 'rm -f "$h"' EXIT
  export GUARD_CHECK="/guard/probes/${id}.js"
  rm -f "$GUARD_TMP/result.json"
  (cd /app && ./node_modules/.bin/jest --runTestsByPath "__tests__/zz_guard_${id}.test.ts" --runInBand --silent --ci > "$GUARD_TMP/jest.log" 2>&1)
  node /guard/probes/report.js "$missing"
  local rc=$?
  rm -f "$h"
  exit $rc
}
