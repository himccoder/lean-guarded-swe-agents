#!/bin/bash
# Existing mocha tests of ark/json-schema (the package the task changes). Writes passing test ids.
out="$1"
tmp="${GUARD_TMP:-/tmp}"
cd /app || exit 2
timeout 800 npx mocha "ark/json-schema/__tests__/**/*.test.ts" --reporter json > "$tmp/mocha.out" 2> "$tmp/mocha.err"
python3 - "$tmp/mocha.out" "$out" <<'PY' || exit 2
import json,sys,re
raw=open(sys.argv[1]).read()
i=raw.find('{\n  "stats"')
if i<0: sys.exit(2)
d=json.JSONDecoder().raw_decode(raw[i:])[0]
ids=sorted({p["fullTitle"] for p in d.get("passes",[])})
if not ids: sys.exit(2)
open(sys.argv[2],"w").write("\n".join("ark/json-schema::"+x for x in ids)+"\n")
PY
exit 0
