#!/bin/bash
# regression.sh <out_file>: existing PromQL tests (promqltest scripts incl. functions.test, promql package tests)
OUT="$1"
cd /app || exit 2
export PATH="$(go env GOPATH)/bin:$PATH"
LOG="${GUARD_TMP:-/tmp}/reg.json"
go test -json -count=1 -timeout 1000s ./promql/promqltest/ ./promql/ > "$LOG" 2> "${LOG}.err"
python3 - "$LOG" "$OUT" <<'PY' 2>/dev/null || exit 2
import json,sys
passed=set()
n=0
for line in open(sys.argv[1]):
    try: e=json.loads(line)
    except Exception: continue
    n+=1
    if e.get("Action")=="pass" and e.get("Test"):
        passed.add(e["Package"]+"::"+e["Test"])
open(sys.argv[2],"w").write("\n".join(sorted(passed))+"\n")
sys.exit(0 if n else 2)
PY
exit 0
