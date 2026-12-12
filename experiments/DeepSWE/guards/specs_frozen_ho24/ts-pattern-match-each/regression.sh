#!/bin/bash
# runs the repo's existing jest suite (excluding guard probe files) and writes passing test ids to $1
OUT="$1"; cd /app || exit 2
rm -f "$GUARD_TMP/reg.json" 2>/dev/null
J="${GUARD_TMP:-/tmp}/reg.json"
timeout 1100 npx jest --ci --colors=false --testPathIgnorePatterns zz_guard_ --json --outputFile="$J" >/dev/null 2>&1
[ -s "$J" ] || exit 2
node -e '
const r=require(process.argv[1]);const out=[];
for(const f of r.testResults){const rel=f.name.replace(/^.*\/tests\//,"tests/");
 if(!f.assertionResults.length)continue;
 for(const a of f.assertionResults) if(a.status==="passed") out.push(rel+"::"+a.fullName);}
require("fs").writeFileSync(process.argv[2],out.join("\n")+"\n");' "$J" "$OUT" || exit 2
exit 0
