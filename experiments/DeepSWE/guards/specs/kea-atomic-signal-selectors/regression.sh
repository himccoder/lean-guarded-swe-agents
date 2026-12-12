#!/bin/bash
# runs the repo's existing jest suite (test/jest/*); writes "file::full test name" for each passing test to $1
out="$1"
cd /app
tmp=$(mktemp -d)
NODE_ENV=test BABEL_ENV=test timeout 800 node_modules/.bin/jest --json --outputFile="$tmp/r.json" > "$tmp/log.txt" 2>&1
if [ ! -s "$tmp/r.json" ]; then echo "jest produced no json"; tail -5 "$tmp/log.txt"; exit 2; fi
node -e '
const r=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));
const lines=[];
for (const f of r.testResults) {
  const name=f.name.replace(/^.*\/test\/jest\//,"test/jest/");
  if (/zz_guard_/.test(name)) continue;
  for (const t of f.assertionResults) if (t.status==="passed") lines.push(name+"::"+t.fullName);
}
require("fs").writeFileSync(process.argv[2],lines.join("\n")+"\n");
console.log("passed tests: "+lines.length);
' "$tmp/r.json" "$out"
exit 0
