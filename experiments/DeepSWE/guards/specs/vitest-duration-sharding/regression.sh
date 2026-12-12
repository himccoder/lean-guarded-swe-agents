#!/bin/bash
# existing tests around sequencers and config resolution; writes passing test ids to $1
OUT=$1
source /guard/probes/build.sh || { echo "build failed"; exit 2; }
cd /app/test/core
rm -f $GUARD_TMP/reg.json
timeout 800 /app/node_modules/.bin/vitest run --project forks test/sequencers.test.ts test/cli-test.test.ts --reporter=json --outputFile=$GUARD_TMP/reg.json > $GUARD_TMP/reg.log 2>&1
[ -f $GUARD_TMP/reg.json ] || { tail -20 $GUARD_TMP/reg.log; exit 2; }
node -e '
const r=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));const ids=[];
for(const f of r.testResults){const rel=f.name.replace(/^.*\/test\/core\//,"");for(const t of f.assertionResults){if(t.status==="passed")ids.push(rel+"::"+t.fullName)}}
require("fs").writeFileSync(process.argv[2],ids.join("\n")+"\n");console.log(ids.length+" passing")
' $GUARD_TMP/reg.json "$OUT"
