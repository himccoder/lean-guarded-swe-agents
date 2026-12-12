#!/bin/bash
# Runs the repo's existing jest suite (unit tests; integration tests are excluded by jest.config.ts) and writes passing test IDs.
out="$1"
cd /app
rm -f "$GUARD_TMP/ctrf.json" 2>/dev/null
D="${GUARD_TMP:-/tmp}/reg"; mkdir -p "$D"
./node_modules/.bin/jest --ci --runInBand --silent --reporters=/opt/jest-ctrf/node_modules/jest-ctrf-json-reporter --testPathIgnorePatterns 'zz_guard_' > "$D/jest.log" 2>&1
# jest-ctrf-json-reporter writes ctrf/ctrf-report.json under cwd
R=/app/ctrf/ctrf-report.json
if [ ! -f "$R" ]; then echo "no ctrf report"; tail -20 "$D/jest.log"; exit 2; fi
node -e '
const r=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));
const ids=r.results.tests.filter(t=>t.status==="passed").map(t=>(t.filePath||t.suite||"")+"::"+t.name);
require("fs").writeFileSync(process.argv[2], ids.join("\n")+"\n");
console.log(ids.length+" passing tests");
' "$R" "$out"
rm -rf /app/ctrf
exit 0
