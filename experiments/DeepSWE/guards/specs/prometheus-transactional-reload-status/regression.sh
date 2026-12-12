#!/bin/bash
# Existing tests around reload, features and the web API of the prometheus binary. Writes passing test IDs to $1.
OUT=$1
cd /app
cp go.mod "$GUARD_TMP/go.mod.bak" 2>/dev/null; cp go.sum "$GUARD_TMP/go.sum.bak" 2>/dev/null
export GOWORK=off
{
  go test -json -count=1 -timeout 800s ./cmd/prometheus -run 'TestFeaturesAPI|TestAutoReloadConfig|TestRuntimeGOGCConfig|TestFailedStartupExitCode|TestTimeMetrics|TestComputeExternalURL|TestDocumentation|TestAgentSuccessfulStartup'
  go test -json -count=1 -timeout 600s ./web/api/v1 -run 'OpenAPI|Config|Status|Features|RuntimeInfo'
} > "$GUARD_TMP/reg.json" 2> "$GUARD_TMP/reg.err"
cp "$GUARD_TMP/go.mod.bak" go.mod 2>/dev/null; cp "$GUARD_TMP/go.sum.bak" go.sum 2>/dev/null
python3 - "$OUT" "$GUARD_TMP/reg.json" <<'PY'
import json, sys
ids = set()
for line in open(sys.argv[2], errors="replace"):
    try:
        e = json.loads(line)
    except Exception:
        continue
    if e.get("Action") == "pass" and e.get("Test"):
        ids.add(e["Package"] + "::" + e["Test"])
open(sys.argv[1], "w").write("\n".join(sorted(ids)) + "\n")
print(len(ids), "passing tests")
sys.exit(0 if ids else 2)
PY
