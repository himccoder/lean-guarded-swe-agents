#!/bin/bash
# Runs the repo's existing mocha suite (lib/__tests) and writes one ID per passing test.
out="$1"
cd /app || exit 2
J="${GUARD_TMP:-/tmp}/mocha.json"
rm -f "$J"
npx mocha lib/__tests --require lib/__tests/helpers/setup.js --reporter json --reporter-option output="$J" >"${GUARD_TMP:-/tmp}/mocha.log" 2>&1
[ -s "$J" ] || { tail -5 "${GUARD_TMP:-/tmp}/mocha.log"; exit 2; }
node -e '
const fs=require("fs");
const r=JSON.parse(fs.readFileSync(process.argv[1],"utf8"));
const seen=new Set();
for (const t of r.passes){ const f=(t.file||"").replace(/^.*\/lib\/__tests\//,""); seen.add(f+"::"+t.fullTitle); }
fs.writeFileSync(process.argv[2],[...seen].sort().join("\n")+"\n");
' "$J" "$out" || exit 2
exit 0
