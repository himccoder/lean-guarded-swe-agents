#!/bin/bash
# Runs the existing Go test suites (vm, parser, env, ast, core, root) and records passing test ids.
cd /app || exit 2
export PATH="$(go env GOPATH)/bin:$PATH"
OUTJ=$(mktemp)
go test -json ./vm/... ./parser/... ./env/... ./ast/... ./core/... . >"$OUTJ" 2>/dev/null
grep -q '"Action"' "$OUTJ" || exit 2
python3 - "$OUTJ" "$1" <<'PY' 2>/dev/null || sed -n 's/.*"Action":"pass".*"Package":"\([^"]*\)","Test":"\([^"]*\)".*/\1::\2/p' "$OUTJ" | sort -u > "$1"
import json,sys
ids=set()
for l in open(sys.argv[1]):
    try: d=json.loads(l)
    except Exception: continue
    if d.get("Action")=="pass" and d.get("Test"): ids.add(d["Package"]+"::"+d["Test"])
open(sys.argv[2],"w").write("\n".join(sorted(ids))+"\n")
PY
exit 0
