#!/bin/bash
# Runs the repo's existing jest tests (ts-jest) with the CTRF reporter; writes passing test ids to $1.
OUT="$1"
cd /app
rm -rf /tmp/ctrf && mkdir -p /tmp/ctrf
npx --no-install jest --ci --reporters=default --reporters=/opt/jest-ctrf/node_modules/jest-ctrf-json-reporter > /tmp/ctrf/jest.log 2>&1
f=$(ls ctrf/ctrf-report.json 2>/dev/null || ls /tmp/ctrf/*.json 2>/dev/null | head -1)
if [ -z "$f" ]; then tail -n 20 /tmp/ctrf/jest.log; exit 2; fi
node -e '
const r=JSON.parse(require("fs").readFileSync(process.argv[1]));
const ids=r.results.tests.filter(t=>t.status==="passed").map(t=>t.filePath+"::"+t.name);
require("fs").writeFileSync(process.argv[2], ids.join("\n")+"\n")' "$f" "$OUT"
rm -rf /app/ctrf
exit 0
