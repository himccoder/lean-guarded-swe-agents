#!/bin/bash
# Runs the existing core test-suite (packages/core/tests) with vitest; writes ids of passing tests.
OUT="$1"
cd /app/packages/core || exit 2
mkdir -p "${GUARD_TMP:-/tmp}"
J="${GUARD_TMP:-/tmp}/reg.json"
rm -f "$J"
timeout 800 npx vitest run --reporter=json --outputFile="$J" >"${GUARD_TMP:-/tmp}/reg.log" 2>&1
[ -s "$J" ] || exit 2
node -e '
const fs=require("fs");
const r=JSON.parse(fs.readFileSync(process.argv[1],"utf8"));
const ids=[];
for(const t of r.testResults){
  if(t.name.includes("zz_guard_")) continue;
  const f=t.name.replace(/^.*\/packages\/core\//,"");
  for(const a of t.assertionResults) if(a.status==="passed") ids.push(f+"::"+a.fullName);
}
fs.writeFileSync(process.argv[2], ids.join("\n")+"\n");
if(!ids.length) process.exit(2);
' "$J" "$OUT" || exit 2
exit 0
