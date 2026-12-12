#!/bin/bash
out="$1"
cd /app/packages/happy-dom || exit 2
J="$GUARD_TMP/reg.json"; [ -n "$GUARD_TMP" ] || J=/tmp/reg.json
timeout 800 npx vitest run test/intersection-observer test/window --reporter=json --outputFile="$J" > /dev/null 2>&1
[ -s "$J" ] || exit 2
node -e '
const j=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));
const out=[];
for(const f of j.testResults){const n=f.name.replace(/^.*packages\/happy-dom\//,"");
 for(const a of f.assertionResults) if(a.status==="passed") out.push(n+"::"+a.fullName);}
require("fs").writeFileSync(process.argv[2],out.join("\n")+"\n");
' "$J" "$out" || exit 2
exit 0
