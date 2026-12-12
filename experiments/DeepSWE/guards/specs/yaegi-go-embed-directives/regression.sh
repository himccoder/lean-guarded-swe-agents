#!/bin/bash
# Runs the interpreter's existing tests (interp, example, cmd, extract, internal) and records passing test IDs.
out="$1"
cd /app || exit 2
export GOFLAGS=-mod=mod GOPROXY=off GOTOOLCHAIN=local
raw="${GUARD_TMP:-/tmp}/regression_raw.json"
go test -json -count=1 -timeout 800s -skip 'TestInterpConsistency' ./interp/... ./example/... ./cmd/... ./extract/... ./internal/... >"$raw" 2>"${GUARD_TMP:-/tmp}/regression_err.txt"
python3 - "$raw" "$out" <<'PY'
import json, sys
passed = set()
n = 0
for line in open(sys.argv[1], errors="replace"):
    try:
        e = json.loads(line)
    except Exception:
        continue
    n += 1
    if e.get("Action") == "pass" and e.get("Test"):
        passed.add(f"{e['Package']}::{e['Test']}")
open(sys.argv[2], "w").write("\n".join(sorted(passed)) + ("\n" if passed else ""))
sys.exit(0 if n else 2)
PY
