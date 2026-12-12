#!/bin/bash
# runs existing tests of the publishing packages; writes passing test IDs
out=$1
cd /app || exit 2
export PATH="$(go env GOPATH)/bin:$PATH"
tmp=$(mktemp)
go test -count=1 -timeout 800s -json ./internal/http/... ./internal/pipe/upload/... ./internal/pipe/artifactory/... ./internal/pipe/blob/... ./pkg/config/... >$tmp 2>/dev/null
python3 - "$tmp" "$out" <<'PY'
import json,sys
ids=set()
for l in open(sys.argv[1]):
    try: e=json.loads(l)
    except Exception: continue
    if e.get("Action")=="pass" and e.get("Test"): ids.add(e["Package"]+"::"+e["Test"])
open(sys.argv[2],"w").write("\n".join(sorted(ids))+"\n")
PY
[ -s "$out" ] || exit 2
exit 0
