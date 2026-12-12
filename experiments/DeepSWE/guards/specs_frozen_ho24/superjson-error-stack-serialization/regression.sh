#!/bin/bash
# usage: regression.sh <out_file>   (cwd /app). Runs the repo's whole vitest suite, writes ids of passing tests.
out="$1"
cd /app || exit 2
tmp=$(mktemp -d)
timeout 800 npx vitest run --reporter=json --outputFile="$tmp/r.json" src > "$tmp/log" 2>&1
[ -f "$tmp/r.json" ] || { tail -20 "$tmp/log"; exit 2; }
node -e '
const fs=require("fs");
const d=JSON.parse(fs.readFileSync(process.argv[1],"utf8"));
const ids=[];
for(const f of d.testResults){
  const rel=f.name.replace(/^.*?\/src\//,"src/");
  for(const a of f.assertionResults) if(a.status==="passed") ids.push(rel+"::"+a.fullName);
}
fs.writeFileSync(process.argv[2],[...new Set(ids)].sort().join("\n")+"\n");
console.log("passed",ids.length,"failed",d.numFailedTests);
' "$tmp/r.json" "$out" || exit 2
exit 0
