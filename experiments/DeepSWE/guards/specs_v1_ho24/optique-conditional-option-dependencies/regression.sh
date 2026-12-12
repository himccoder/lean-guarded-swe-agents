#!/bin/bash
# Runs the existing @optique/core test suite (node:test, JUnit reporter) and lists passing tests.
OUT="$1"
cd /app/packages/core || exit 2
if [ ! -d dist ] || [ -n "$(find src -newer dist -name '*.ts' 2>/dev/null | head -1)" ]; then
  npx tsdown >"$GUARD_TMP/build.log" 2>&1 || { echo "build failed"; tail -5 "$GUARD_TMP/build.log"; exit 2; }
fi
node --experimental-transform-types --no-warnings --test --test-reporter=junit --test-reporter-destination="$GUARD_TMP/junit.xml" src/*.test.ts >"$GUARD_TMP/test.log" 2>&1
[ -s "$GUARD_TMP/junit.xml" ] || { echo "no junit output"; tail -5 "$GUARD_TMP/test.log"; exit 2; }
python3 - "$GUARD_TMP/junit.xml" "$OUT" <<'PY' || node -e '
const fs=require("fs");const x=fs.readFileSync(process.argv[1],"utf8");const out=[];
const re=/<testcase\s+([^>]*?)(\/>|>([\s\S]*?)<\/testcase>)/g;let m;
while((m=re.exec(x))){const nm=/name="([^"]*)"/.exec(m[1]);const cl=/classname="([^"]*)"/.exec(m[1]);const f=/file="([^"]*)"/.exec(m[1]);
 if(m[3]&&/<(failure|error|skipped)/.test(m[3]))continue; out.push((f?f[1].replace(/^.*packages\/core\//,""):cl?cl[1]:"")+"::"+nm[1]);}
fs.writeFileSync(process.argv[2],out.join("\n")+"\n");' "$GUARD_TMP/junit.xml" "$OUT"
import sys,xml.etree.ElementTree as ET
t=ET.parse(sys.argv[1]);out=[]
for tc in t.iter("testcase"):
    if any(c.tag in("failure","error","skipped") for c in tc): continue
    out.append((tc.get("file") or tc.get("classname") or "")+"::"+tc.get("name"))
open(sys.argv[2],"w").write("\n".join(out)+"\n")
PY
exit 0
