#!/bin/bash
# run_probe <ID> [strict]: copy lib.ts + <ID>.test.ts into platform-node/test as zz_guard_*, run vitest, map verdict to exit code.
run_probe() {
  local ID="$1" STRICT="${2:-0}"
  local T=/app/packages/platform-node/test
  export GUARD_TMP="${GUARD_TMP:-$(mktemp -d)}"
  export GUARD_STRICT="$STRICT"
  rm -f "$GUARD_TMP/verdict.json"
  cp /guard/probes/lib.ts "$T/zz_guard_lib.ts"
  cp "/guard/probes/$ID.test.ts" "$T/zz_guard_$ID.test.ts"
  trap 'rm -f '"$T"'/zz_guard_lib.ts '"$T"'/zz_guard_'"$ID"'.test.ts' EXIT
  (cd /app/packages/platform-node && timeout 250 npx vitest run "test/zz_guard_$ID.test.ts" --reporter=dot >"$GUARD_TMP/vitest.log" 2>&1)
  node -e '
const fs=require("fs");const id=process.argv[1],strict=process.argv[2]==="1";
let r=[];try{r=JSON.parse(fs.readFileSync(process.env.GUARD_TMP+"/verdict.json","utf8"))}catch(e){}
const log=fs.readFileSync(process.env.GUARD_TMP+"/vitest.log","utf8").split("\n").filter(l=>l.trim()).slice(-8).map(l=>l.slice(0,200));
if(r.length===0){
  if(strict){console.log(id+": the test file could not run (build/import error). "+log.slice(-4).join(" | "));process.exit(1)}
  console.log(id+": no verdict (vitest could not run the scenario): "+log.slice(-3).join(" | "));process.exit(2)}
const v=r.filter(x=>x.status==="viol"),s=r.filter(x=>x.status==="skip");
if(v.length){v.slice(0,5).forEach(x=>console.log(x.name+": "+x.msg));process.exit(1)}
if(s.length){s.slice(0,5).forEach(x=>console.log("could not evaluate "+x.name+": "+x.msg));process.exit(2)}
process.exit(0)' "$ID" "$STRICT"
}
