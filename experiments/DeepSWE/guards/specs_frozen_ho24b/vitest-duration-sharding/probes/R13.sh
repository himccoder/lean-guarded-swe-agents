#!/bin/bash
# e2e: recordFileDurations writes the history file after a real run
source /guard/probes/build.sh || { echo "could not build vitest (build.log): $(tail -3 $GUARD_TMP/build.log)"; exit 2; }
P=/app/test/core/zz_guard_R13
rm -rf $P; mkdir -p $P
trap 'rm -rf $P' EXIT
cat > $P/vitest.config.mjs <<'EOT'
export default { test: { globals: true, include: ['*.test.js'], pool: 'forks', reporters: ['dot'], sequence: JSON.parse(process.env.GUARD_SEQ || '{}') } }
EOT
for n in a b; do echo "test('$n', async () => { await new Promise(r => setTimeout(r, 150)); expect(1).toBe(1) })" > $P/$n.test.js; done
runv() { (cd $P && GUARD_SEQ="$1" timeout 250 node /app/packages/vitest/vitest.mjs run --config vitest.config.mjs --root $P > $GUARD_TMP/run.log 2>&1); }
chk() { node -e "$1" $P; }
# default: no history written
runv '{}' || { echo "vitest run failed: $(tail -5 $GUARD_TMP/run.log)"; exit 2; }
[ -e $P/duration-history.json ] && { echo "recordFileDurations default false, but duration-history.json was written"; exit 1; }
# maxRuns=1, nested path, other entries preserved
mkdir -p $P/hist/sub; echo '{"other.test.js": {"duration": 77, "recordedAt": 5}}' > $P/hist/sub/h.json
rm -rf $P/hist/sub; mkdir -p $P/hist
echo '{"other.test.js": {"duration": 77, "recordedAt": 5}}' > $P/seed.json
mkdir -p $P/hist2; cp $P/seed.json $P/hist2/h.json
runv '{"recordFileDurations":true,"durationHistoryPath":"hist2/h.json"}' || { echo "vitest run failed: $(tail -5 $GUARD_TMP/run.log)"; exit 2; }
runv '{"recordFileDurations":true,"durationHistoryPath":"newdir/deep/h.json"}' || { echo "vitest run failed: $(tail -5 $GUARD_TMP/run.log)"; exit 2; }
node -e '
const fs=require("fs");const p=process.argv[1];const out=[];
function rd(f){try{return JSON.parse(fs.readFileSync(p+"/"+f,"utf8"))}catch(e){return null}}
for (const f of ["hist2/h.json","newdir/deep/h.json"]) {
  const h=rd(f);
  if(!h){out.push("recordFileDurations=true, durationHistoryPath="+f+": history file missing or not JSON after the run (parent dirs must be created)");continue}
  for (const k of ["a.test.js","b.test.js"]) {
    const e=h[k];
    if(!e||typeof e!=="object"||!Number.isInteger(e.duration)||e.duration<=0||typeof e.recordedAt!=="number"||"observations" in e) out.push("maxRuns=1: expected "+f+"[\""+k+"\"] = {duration:<positive integer ms>, recordedAt:<number>}, got "+JSON.stringify(e))
  }
}
const h=rd("hist2/h.json");
if(h&&!JSON.stringify(h["other.test.js"]||null).includes("77")) out.push("existing entry for other file not preserved in hist2/h.json: "+JSON.stringify(h["other.test.js"]));
if(out.length){console.log(out.slice(0,5).join("\n"));process.exit(1)}
' $P || exit $?
# maxRuns=2 with seeded observations: keep the 2 most recent, multi format
mkdir -p $P/m
echo '{"a.test.js":{"observations":[{"duration":1,"recordedAt":1},{"duration":2,"recordedAt":2}]}}' > $P/m/h.json
runv '{"recordFileDurations":true,"durationHistoryPath":"m/h.json","durationHistoryMaxRuns":2}' || { echo "vitest run failed: $(tail -5 $GUARD_TMP/run.log)"; exit 2; }
node -e '
const fs=require("fs");const h=JSON.parse(fs.readFileSync(process.argv[1]+"/m/h.json","utf8"));
const e=h["a.test.js"];const o=e&&e.observations;
if(!Array.isArray(o)||o.length!==2||!o.some(x=>x.duration===2&&x.recordedAt===2)||o.some(x=>x.duration===1)){console.log("durationHistoryMaxRuns=2 with seeded observations (1@1, 2@2) plus one new run: expected {observations:[2@2, <new>]} (2 most recent), got "+JSON.stringify(e));process.exit(1)}
if(!(h["b.test.js"]&&Array.isArray(h["b.test.js"].observations))){console.log("maxRuns>1 must write {observations:[...]} for b.test.js, got "+JSON.stringify(h["b.test.js"]));process.exit(1)}
' $P
